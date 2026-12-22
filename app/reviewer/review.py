"""review_diff(): a whole review, as one function. Three modes:

- diff only (M1):     diff -> ruff -> one LLM call -> post-filter
- related code (M3):  same, plus related code from the index in the prompt (`repo=...`)
- agent (M4):         diff -> ruff -> the reviewer agent looks things up with tools in a loop
                      -> post-filter (`repo=..., agent=True`)

The CLI, the eval and later the API all call this. Code for rules (ruff, post-filter), the LLM
for judgement, in every mode.
"""

import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from app.db import connect
from app.diff import FileDiff, commentable_lines, format_for_llm, parse_diff
from app.lint import BASE_REF, LintFinding, build_pr_tree, lint_diff
from app.llm import CallLog, call_structured, tracing
from app.retrieve.context import Context, build_context
from app.reviewer.agent import AgentResult, run_agent
from app.reviewer.filter import DroppedComment, filter_comments
from app.reviewer.prompt import SYSTEM_PROMPT, build_user_message
from app.schemas import ReviewComment, ReviewResult
from app.tools.repo import RepoTools

EFFORTS = ("low", "medium", "high", "xhigh", "max")


@dataclass
class ReviewOutput:
    summary: str
    comments: list[ReviewComment]  # LLM comments that passed the post-filter
    dropped: list[DroppedComment]  # LLM comments the post-filter removed, with reasons
    ruff: list[LintFinding]  # linter findings on added lines (shown, not scored)
    log: CallLog  # tokens, cost, latency of the LLM call (agent: all its calls added up)
    context: Context | None = None  # the related code shown to the LLM (None = diff only)
    context_seconds: float = 0.0  # time spent picking it
    agent: AgentResult | None = None  # agent mode: conversation, per-call logs, steps, wrap-up


def total_log(logs: list[CallLog]) -> CallLog:
    """One CallLog for several calls (an agent run): counts, cost and latency added up."""
    input_tokens = 0
    output_tokens = 0
    cache_read_tokens = 0
    cache_write_tokens = 0
    cost_usd = 0
    latency_s = 0
    timestamp = 0
    agent = ""
    model = ""
    effort = ""
    stop_reason = ""
    ok = False
    error = ""

    for index, log in enumerate(logs):
        input_tokens = input_tokens + log.input_tokens
        output_tokens = output_tokens + log.output_tokens
        cache_read_tokens = cache_read_tokens + log.cache_read_tokens
        cache_write_tokens = cache_write_tokens + log.cache_write_tokens
        cost_usd = cost_usd + (0 if log.cost_usd is None else log.cost_usd)
        latency_s = latency_s + log.latency_s
        if index == 0:
            timestamp = log.timestamp
            agent = log.agent
            model = log.model
            effort = log.effort
            stop_reason = log.stop_reason
            ok = log.ok
            error = log.error

    return CallLog(
        timestamp=timestamp,
        agent=agent,
        model=model,
        effort=effort,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_read_tokens=cache_read_tokens,
        cache_write_tokens=cache_write_tokens,
        cost_usd=cost_usd,
        latency_s=latency_s,
        stop_reason=stop_reason,
        ok=ok,
        error=error,
    )


def review_diff(
    diff: str,
    title: str = "",
    description: str = "",
    repo: str | None = None,
    agent: bool = False,
) -> ReviewOutput:
    """Review one PR. Raises PatchError (diff doesn't fit the base) or LLMError.

    repo: name of an indexed repo (python -m app.index.build) to take related code from.
    agent: let the reviewer agent look things up with tools (needs repo).

    With Langfuse keys set, the whole review is one trace: LLM calls and tool calls nest under it.
    """
    with tracing.observation(
        "review",
        "agent" if agent else "chain",
        input={"title": title, "description": description, "diff": diff},
        metadata={"repo": repo, "agent": agent},
    ) as trace:
        out = _review_diff(diff, title, description, repo, agent)
        if trace is not None:
            trace.update(
                output={"summary": out.summary, "comments": [c.model_dump() for c in out.comments]},
                metadata={"repo": repo, "agent": agent, "cost_usd": out.log.cost_usd},
            )
        return out


def _review_diff(
    diff: str, title: str, description: str, repo: str | None, agent: bool
) -> ReviewOutput:
    """review_diff without the trace around it."""
    load_dotenv()
    model = os.environ.get("REVIEWER_MODEL", "claude-sonnet-5-5")
    effort = os.environ.get("REVIEWER_EFFORT", "medium")
    if effort not in EFFORTS:
        raise ValueError(f"REVIEWER_EFFORT must be one of {EFFORTS}, got {effort!r}")

    files = parse_diff(diff)

    # 1. Code for rules: ruff on the PR's rebuilt code. Also proves the diff applies.
    ruff = lint_diff(diff)

    if agent:
        if not repo:
            raise ValueError("agent mode needs an indexed repo (repo=...)")
        return _review_with_agent(files, diff, title, description, ruff, repo, model, effort)

    # 2. Code: related code from the index (definitions, callers, similar code).
    context = None
    start = time.perf_counter()
    if repo:
        with connect() as conn:
            context = build_context(conn, repo, diff)
    context_seconds = time.perf_counter() - start

    # 3. LLM for judgement: one call with the numbered diff, PR text, ruff findings, related code.
    related = context.chunks if context else []
    user = build_user_message(title, description, format_for_llm(files), ruff, related)
    result, log = call_structured(
        agent="reviewer",
        system=SYSTEM_PROMPT,
        user=user,
        output_type=ReviewResult,
        model=model,
        effort=effort,
    )

    # 4. Code again: drop comments that break rules we can check.
    kept, dropped = filter_comments(result.comments, commentable_lines(files), ruff)

    return ReviewOutput(result.summary, kept, dropped, ruff, log, context, context_seconds)


def _review_with_agent(
    files: list[FileDiff],
    diff: str,
    title: str,
    description: str,
    ruff: list[LintFinding],
    repo: str,
    model: str,
    effort: str,
) -> ReviewOutput:
    """M4: the first message has the PR only (option A); the agent fetches code with tools."""
    user = build_user_message(title, description, format_for_llm(files), ruff)
    # The PR's code on disk for read_file; deleted when the `with` block ends.
    with tempfile.TemporaryDirectory(prefix="codepair_agent_") as tmp, connect() as conn:
        tree = Path(tmp)
        build_pr_tree(Path(os.environ["TARGET_REPO_PATH"]), BASE_REF, diff, tree)
        result = run_agent(RepoTools(conn, repo, tree), user, model=model, effort=effort)

    if result.review is None:  # even the wrap-up call gave no valid review
        review = ReviewResult(
            summary="(no review: the agent ended without submitting)", comments=[]
        )
    else:
        review = result.review
    kept, dropped = filter_comments(review.comments, commentable_lines(files), ruff)
    return ReviewOutput(review.summary, kept, dropped, ruff, total_log(result.logs), agent=result)
