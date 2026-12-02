"""review_diff(): the whole single-pass review, as one function.

diff -> ruff (code) -> [related code from the index (code, M3)] -> one LLM call (judgement)
     -> post-filter (code) -> ReviewOutput.
The CLI, the eval and later the API all call this. Related code is added only when `repo` (the
name of an indexed repo) is given; without it this is the M1 diff-only review.
"""

import os
import time
from dataclasses import dataclass

from dotenv import load_dotenv

from app.db import connect
from app.diff import commentable_lines, format_for_llm, parse_diff
from app.lint import LintFinding, lint_diff
from app.llm import CallLog, call_structured
from app.retrieve.context import Context, build_context
from app.reviewer.filter import DroppedComment, filter_comments
from app.reviewer.prompt import SYSTEM_PROMPT, build_user_message
from app.schemas import ReviewComment, ReviewResult

EFFORTS = ("low", "medium", "high", "xhigh", "max")


@dataclass
class ReviewOutput:
    summary: str
    comments: list[ReviewComment]  # LLM comments that passed the post-filter
    dropped: list[DroppedComment]  # LLM comments the post-filter removed, with reasons
    ruff: list[LintFinding]  # linter findings on added lines (shown, not scored)
    log: CallLog  # tokens, cost, latency of the LLM call
    context: Context | None = None  # the related code shown to the LLM (None = diff only)
    context_seconds: float = 0.0  # time spent picking it


def review_diff(
    diff: str, title: str = "", description: str = "", repo: str | None = None
) -> ReviewOutput:
    """Review one PR. Raises PatchError (diff doesn't fit the base) or LLMError.

    repo: name of an indexed repo (python -m app.index.build) to take related code from.
    """
    load_dotenv()
    model = os.environ.get("REVIEWER_MODEL", "claude-sonnet-5-5")
    effort = os.environ.get("REVIEWER_EFFORT", "medium")
    if effort not in EFFORTS:
        raise ValueError(f"REVIEWER_EFFORT must be one of {EFFORTS}, got {effort!r}")

    files = parse_diff(diff)

    # 1. Code for rules: ruff on the PR's rebuilt code. Also proves the diff applies.
    ruff = lint_diff(diff)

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
