"""Review eval: run the reviewer on every PR in a PR folder (default evals/prs/) and score it.

    python -m evals.run_review_eval --label m1-baseline
    python -m evals.run_review_eval --label try --prs pr_01 pr_04     (only some PRs)
    python -m evals.run_review_eval --label m3-rag --repo marshmallow  (+ related code, M3)
    python -m evals.run_review_eval --label m4-agent --repo marshmallow --agent  (agent, M4)
    python -m evals.run_review_eval --label cl-diff --prs-dir evals/prs_context_loader  (another set)

Per PR:
  1. review_diff() -> comments (the reviewer sees only diff + title + description)
  2. recall:    for each planted bug, comments on the same file within +-LINE_TOLERANCE lines
                are candidates; the judge decides "same bug?". Caught if any says yes.
  3. precision: a comment that matched a bug is real; any other comment goes to the judge
                ("real problem?").
Recall is also split by bugs that need code outside the diff (`needs_other_files`): that is where
related code should help. With --repo, each PR also records whether a labelled needed chunk
reached the prompt (`needed_chunks`; read here only, never passed to the reviewer). With
--agent, it records instead whether the agent's tool results showed a needed chunk, and at which
step (evals/trace.py), plus its steps, tool calls and wrap-ups.
Then totals -> recall, precision, false alarms on clean PRs, cost and latency (mean, p95),
printed and saved to docs/eval/review_<date>_<label>.md and .json.
"""

import argparse
import json
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from app.db import connect
from app.diff import format_for_llm, parse_diff
from app.lint import PatchError
from app.llm import LLMError, tracing
from app.reviewer.agent import AgentResult
from app.reviewer.load import load_pr
from app.reviewer.review import review_diff
from app.schemas import AssistantTurn
from evals.judge import _settings as judge_settings
from evals.judge import judge_real_problem, judge_same_bug
from evals.metrics import mean, p95, precision, recall
from evals.trace import needed_seen

PRS_DIR = Path("evals/prs")
REPORT_DIR = Path("docs/eval")
LINE_TOLERANCE = 3


@dataclass
class CommentResult:
    file: str
    line: int
    severity: str
    message: str
    real: bool  # judged a real problem (or matched a planted bug)
    matched_bug: int | None  # index of the planted bug it caught, if any
    judge_reason: str


@dataclass
class PRResult:
    pr_id: str
    clean: bool
    bugs_total: int = 0
    bugs_caught: int = 0
    cross_file_total: int = 0  # bugs with needs_other_files
    cross_file_caught: int = 0
    comments: list[CommentResult] = field(default_factory=list)
    dropped: int = 0  # comments removed by the reviewer's post-filter
    reviewer_cost: float = 0.0
    review_latency: float = 0.0  # whole review_diff(): parse + ruff + LLM + post-filter
    llm_latency: float = 0.0  # only the Claude call inside it
    judge_cost: float = 0.0
    model: str = ""
    effort: str = ""
    context_chunks: int = 0  # related code shown to the reviewer (0 without --repo)
    context_lines: int = 0
    context_seconds: float = 0.0
    needed_in_context: bool | None = None  # None = no needed_chunks labels, or no --repo
    agent_steps: int = 0  # agent mode: LLM calls made
    wrapped_up: bool | None = None  # agent mode: ended by the wrap-up call
    agent_calls: list[str] = field(default_factory=list)  # agent mode: tool calls, per step
    needed_seen_at: dict[str, int] = field(default_factory=dict)  # needed chunk id -> step seen
    error: str | None = None


def chunk_ranges(repo: str, ids: list[str]) -> dict[str, tuple[int, int]]:
    """Line ranges of the given chunks in the index (the needed chunks of a PR)."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, start_line, end_line FROM chunks WHERE repo = %s AND id = ANY(%s)",
            (repo, ids),
        ).fetchall()
    return {r["id"]: (r["start_line"], r["end_line"]) for r in rows}


def record_agent(result: PRResult, run: AgentResult, needed: list[str], repo: str) -> None:
    """Agent mode: steps, wrap-up, the calls of each step, and which needed chunks it saw."""
    result.agent_steps = run.steps
    result.wrapped_up = run.wrapped_up
    for turn in (m for m in run.messages if isinstance(m, AssistantTurn)):
        names = [
            c.name if c.name == "submit_review" else f"{c.name}({', '.join(map(repr, c.args.values()))})"
            for c in turn.tool_calls
        ]
        result.agent_calls.append(", ".join(names) or "(no tool calls)")
    if needed:
        result.needed_seen_at = needed_seen(run.messages, chunk_ranges(repo, needed))
        result.needed_in_context = bool(result.needed_seen_at)


def evaluate_pr(meta_path: Path, repo: str | None = None, agent: bool = False) -> PRResult:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    bugs = meta.get("bugs", [])
    result = PRResult(pr_id=meta["id"], clean=meta.get("clean", False), bugs_total=len(bugs))
    result.cross_file_total = sum(1 for b in bugs if b.get("needs_other_files"))

    # 1. The reviewer. load_pr hands it only diff + title + description.
    pr = load_pr(meta_path.with_suffix(".diff"))
    start = time.perf_counter()  # a stopwatch: seconds, only differences are meaningful
    try:
        out = review_diff(pr.diff, pr.title, pr.description, repo=repo, agent=agent)
    except (PatchError, LLMError) as e:
        result.error = f"reviewer: {type(e).__name__}: {e}"
        if isinstance(e, LLMError):
            result.reviewer_cost = e.log.cost_usd or 0.0
        return result
    result.reviewer_cost = out.log.cost_usd or 0.0
    result.review_latency = time.perf_counter() - start
    result.llm_latency = out.log.latency_s
    result.model, result.effort = out.log.model, out.log.effort
    result.dropped = len(out.dropped)
    if out.context is not None:
        result.context_chunks = len(out.context.chunks)
        result.context_lines = sum(len(c.text.splitlines()) for c in out.context.chunks)
        result.context_seconds = out.context_seconds
        needed = {n for b in bugs for n in b.get("needed_chunks", [])}
        if needed:
            result.needed_in_context = any(c.id in needed for c in out.context.chunks)
    if out.agent is not None:
        needed_ids = sorted({n for b in bugs for n in b.get("needed_chunks", [])})
        record_agent(result, out.agent, needed_ids, repo or "")

    files = parse_diff(pr.diff)
    matched: dict[int, tuple[int, str]] = {}  # comment index -> (bug index, judge reason)

    try:
        # 2. Recall: does any nearby comment describe each planted bug?
        for bug_i, bug in enumerate(bugs):
            candidates = [
                i for i, c in enumerate(out.comments)
                if c.file == bug["file"] and abs(c.line - bug["line"]) <= LINE_TOLERANCE
                and i not in matched  # one comment can catch only one bug
            ]
            for i in candidates:
                verdict, log = judge_same_bug(bug, out.comments[i], files)
                result.judge_cost += log.cost_usd or 0.0
                if verdict.yes:
                    matched[i] = (bug_i, verdict.reason)
                    result.bugs_caught += 1
                    result.cross_file_caught += bool(bug.get("needs_other_files"))
                    break  # this bug is caught; no need to judge more candidates

        # 3. Precision: is each comment a real problem?
        numbered = format_for_llm(files)
        for i, c in enumerate(out.comments):
            if i in matched:
                bug_i, reason = matched[i]
                real, matched_bug = True, bug_i
            else:
                verdict, log = judge_real_problem(c, pr.title, pr.description, numbered)
                result.judge_cost += log.cost_usd or 0.0
                real, matched_bug, reason = verdict.yes, None, verdict.reason
            result.comments.append(
                CommentResult(c.file, c.line, c.severity, c.message, real, matched_bug, reason)
            )
    except LLMError as e:
        result.error = f"judge: {e}"
    return result


def summarise(results: list[PRResult]) -> dict:
    ok = [r for r in results if r.error is None]
    bug_prs = [r for r in ok if not r.clean]
    clean_prs = [r for r in ok if r.clean]
    all_comments = [c for r in ok for c in r.comments]
    return {
        "prs_run": len(results),
        "prs_failed": len(results) - len(ok),
        "bugs_total": sum(r.bugs_total for r in bug_prs),
        "bugs_caught": sum(r.bugs_caught for r in bug_prs),
        "recall": recall(sum(r.bugs_caught for r in bug_prs), sum(r.bugs_total for r in bug_prs)),
        "cross_file_total": sum(r.cross_file_total for r in bug_prs),
        "cross_file_caught": sum(r.cross_file_caught for r in bug_prs),
        "comments_total": len(all_comments),
        "comments_real": sum(c.real for c in all_comments),  # True counts as 1
        "precision": precision(sum(c.real for c in all_comments), len(all_comments)),
        "clean_prs": len(clean_prs),
        "false_alarms_on_clean": sum(not c.real for r in clean_prs for c in r.comments),
        "comments_dropped_by_filter": sum(r.dropped for r in ok),
        "reviewer_cost_mean": mean([r.reviewer_cost for r in ok]),
        "reviewer_cost_p95": p95([r.reviewer_cost for r in ok]),
        "review_latency_mean": mean([r.review_latency for r in ok]),
        "review_latency_p95": p95([r.review_latency for r in ok]),
        "llm_latency_mean": mean([r.llm_latency for r in ok]),
        "llm_latency_p95": p95([r.llm_latency for r in ok]),
        "context_lines_mean": mean([r.context_lines for r in ok]),
        "context_seconds_mean": mean([r.context_seconds for r in ok]),
        "needed_in_context": sum(r.needed_in_context is True for r in ok),
        "needed_labelled": sum(r.needed_in_context is not None for r in ok),
        "agent_steps_mean": mean([r.agent_steps for r in ok if r.agent_steps]),
        "agent_wrapped_up": sum(r.wrapped_up is True for r in ok),
        "judge_cost_total": sum(r.judge_cost for r in results),
        "total_cost": sum(r.reviewer_cost + r.judge_cost for r in results),
    }


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.0%}"  # 0.75 -> "75%"


def _num(x: float | None, fmt: str) -> str:
    return "n/a" if x is None else format(x, fmt)


def _needed(x: bool | None) -> str:
    return "-" if x is None else ("yes" if x else "NO")


def render_markdown(
    label: str,
    results: list[PRResult],
    s: dict,
    repo: str | None,
    agent: bool = False,
    prs_dir: Path = PRS_DIR,
) -> str:
    first_ok = next((r for r in results if r.error is None), None)  # first match, or None
    judge_model, judge_effort = judge_settings()
    lines = [
        f"# Review eval: {label} ({date.today().isoformat()})",
        "",
        (  # two strings side by side inside ( ) are joined into one
            f"Reviewer: {first_ok.model if first_ok else '?'} "
            f"(effort {first_ok.effort if first_ok else '?'})  |  "
            f"Judge: {judge_model} (effort {judge_effort})  |  Line tolerance: +-{LINE_TOLERANCE}"
            f"  |  Related code: "
            + (
                f"agent with tools on index {repo!r} (PR only up front)"
                if agent
                else (f"from index {repo!r}" if repo else "none (diff only)")
            )
        ),
        "",
        f"PR set: `{prs_dir.as_posix()}`",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| PRs run (failed) | {s['prs_run']} ({s['prs_failed']}) |",
        f"| Bug recall | {_pct(s['recall'])} ({s['bugs_caught']}/{s['bugs_total']}) |",
        f"| ...bugs needing other files | {s['cross_file_caught']}/{s['cross_file_total']} |",
        f"| ...bugs visible in the diff | {s['bugs_caught'] - s['cross_file_caught']}/{s['bugs_total'] - s['cross_file_total']} |",
        f"| Precision | {_pct(s['precision'])} ({s['comments_real']}/{s['comments_total']} comments real) |",
        f"| False alarms on clean PRs | {s['false_alarms_on_clean']} across {s['clean_prs']} clean PRs |",
        f"| Comments dropped by post-filter | {s['comments_dropped_by_filter']} |",
        f"| Reviewer cost per PR (mean / p95) | ${_num(s['reviewer_cost_mean'], '.4f')} / ${_num(s['reviewer_cost_p95'], '.4f')} |",
        f"| Review latency per PR, whole pipeline (mean / p95) | {_num(s['review_latency_mean'], '.1f')}s / {_num(s['review_latency_p95'], '.1f')}s |",
        f"| ...of which the LLM call (mean / p95) | {_num(s['llm_latency_mean'], '.1f')}s / {_num(s['llm_latency_p95'], '.1f')}s |",
        f"| Related code per PR (mean lines / mean s) | {_num(s['context_lines_mean'], '.0f')} / {_num(s['context_seconds_mean'], '.1f')}s |",
        f"| Needed chunk {'seen by the agent' if agent else 'reached the prompt'} | {s['needed_in_context']}/{s['needed_labelled']} labelled PRs |",
        f"| Agent steps per PR (mean) / wrap-ups | {_num(s['agent_steps_mean'], '.1f')} / {s['agent_wrapped_up']} |",
        f"| Judge cost (total) | ${s['judge_cost_total']:.4f} |",
        f"| Total cost of this run | ${s['total_cost']:.4f} |",
        "",
        "## Per PR",
        "",
        "| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        real = sum(c.real for c in r.comments)
        lines.append(
            f"| {r.pr_id} | {'yes' if r.clean else 'no'} | {r.bugs_caught}/{r.bugs_total} | "
            f"{len(r.comments)} ({real}) | {r.context_lines} ({_needed(r.needed_in_context)}) | {r.reviewer_cost:.4f} | {r.review_latency:.1f}s ({r.llm_latency:.1f}s) | "
            f"{r.error or ''} |"
        )
    if agent:
        lines += ["", "## Agent runs", ""]
        for r in results:
            seen = ", ".join(f"{cid.split('::')[1]} @ step {step}" for cid, step in r.needed_seen_at.items())
            wrap = " (wrap-up)" if r.wrapped_up else ""
            lines.append(f"- **{r.pr_id}**: {r.agent_steps} steps{wrap}; needed seen: {seen or '-'}")
            lines += [f"  {i}. {calls}" for i, calls in enumerate(r.agent_calls, start=1)]
    lines += ["", "## Comments", ""]
    for r in results:
        for c in r.comments:
            tag = f"caught bug {c.matched_bug}" if c.matched_bug is not None else (
                "real" if c.real else "NOT real"
            )
            lines.append(f"- **{r.pr_id}** `{c.file}:{c.line}` [{c.severity}] {tag}: {c.judge_reason}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the reviewer on a folder of labelled PRs.")
    parser.add_argument("--label", required=True, help="name of this run, e.g. m1-baseline")
    parser.add_argument("--prs", nargs="*", help="only these PR ids, e.g. pr_01 pr_04")
    parser.add_argument("--repo", help="indexed repo to add related code from, e.g. marshmallow")
    parser.add_argument("--agent", action="store_true", help="reviewer agent with tools (needs --repo)")
    parser.add_argument(
        "--prs-dir", type=Path, default=PRS_DIR, help=f"folder of pr_*.json/.diff (default {PRS_DIR})"
    )
    args = parser.parse_args()
    if args.agent and not args.repo:
        parser.error("--agent needs --repo")

    meta_paths = sorted(args.prs_dir.glob("pr_*.json"))
    if not meta_paths:
        parser.error(f"no pr_*.json in {args.prs_dir}")
    if args.prs:
        meta_paths = [p for p in meta_paths if p.stem in args.prs]  # .stem = name without .json

    results = []
    for path in meta_paths:
        print(f"{path.stem} ...", end=" ", flush=True)
        # With Langfuse keys set: one trace per PR, the review and the judge calls nested in it.
        with tracing.observation(f"eval {path.stem}", "chain", metadata={"label": args.label}):
            r = evaluate_pr(path, args.repo, args.agent)
        status = r.error or f"bugs {r.bugs_caught}/{r.bugs_total}, comments {len(r.comments)}"
        print(status)
        results.append(r)

    s = summarise(results)
    report = render_markdown(args.label, results, s, args.repo, args.agent, args.prs_dir)
    print("\n" + report)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    base = REPORT_DIR / f"review_{date.today().isoformat()}_{args.label}"
    base.with_suffix(".md").write_text(report, encoding="utf-8")
    raw = {
        "label": args.label,
        "repo": args.repo,
        "agent": args.agent,
        "prs_dir": args.prs_dir.as_posix(),
        "summary": s,
        "prs": [asdict(r) for r in results],
    }
    base.with_suffix(".json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    print(f"saved {base}.md and .json")
    tracing.flush()


if __name__ == "__main__":
    main()
