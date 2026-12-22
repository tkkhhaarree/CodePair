"""Review one PR from the command line.

python -m app.reviewer evals/prs/pr_01.diff                     (diff only)
python -m app.reviewer evals/prs/pr_23.diff --repo marshmallow  (+ related code)
python -m app.reviewer evals/prs/pr_23.diff --repo marshmallow --agent  (agent with tools)
"""

import argparse
import sys
import textwrap
import time

from app.lint import PatchError
from app.llm import LLMError, tracing
from app.reviewer.agent import AgentResult
from app.reviewer.load import load_pr
from app.reviewer.review import review_diff
from app.schemas import AssistantTurn


def indent(text: str) -> str:
    """Wrap long text at 96 characters and indent it under its comment."""
    return textwrap.fill(text, width=96, initial_indent="    ", subsequent_indent="    ")


def print_trace(result: AgentResult) -> None:
    """Which tools the agent called, step by step (the conversation minus the code it read)."""
    turns = [m for m in result.messages if isinstance(m, AssistantTurn)]
    wrap = " (wrap-up call)" if result.wrapped_up else ""
    print(f"Agent: {result.steps} step(s){wrap}")
    for number, turn in enumerate(turns, start=1):
        calls = ", ".join(
            f"{c.name}({', '.join(f'{k}={v!r}' for k, v in c.args.items())})"
            if c.name != "submit_review"
            else "submit_review(...)"
            for c in turn.tool_calls
        )
        print(f"  {number}. {calls or '(no tool calls)'}")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Review one PR diff.")
    parser.add_argument("diff", help="path to the .diff file (title/description from the .json)")
    parser.add_argument("--repo", help="indexed repo to add related code from, e.g. marshmallow")
    parser.add_argument("--agent", action="store_true", help="agent with tools (needs --repo)")
    args = parser.parse_args()
    if args.agent and not args.repo:
        parser.error("--agent needs --repo")

    pr = load_pr(args.diff)
    print(f"PR: {pr.title or '(no title)'}\n")

    start = time.perf_counter()
    try:
        out = review_diff(pr.diff, pr.title, pr.description, repo=args.repo, agent=args.agent)
    except PatchError as e:
        print(f"The diff does not apply to the base branch:\n{e}")
        return 1
    except LLMError as e:
        print(f"Review failed: {e}  (cost so far: ${e.log.cost_usd or 0:.4f})")
        return 1

    if out.agent is not None:
        print_trace(out.agent)

    if out.context is not None:
        lines = sum(len(c.text.splitlines()) for c in out.context.chunks)
        print(
            f"Related code ({len(out.context.chunks)} chunks, {lines} lines, "
            f"{out.context_seconds:.1f}s):"
        )
        for c in out.context.chunks:
            print(f"  {c.path}:{c.start_line}-{c.end_line}  {c.qualname}")
        print()

    print("Summary:")
    print(indent(out.summary))

    print(f"\nComments ({len(out.comments)}):")
    for c in sorted(out.comments, key=lambda c: (c.file, c.line)):
        print(f"\n  [{c.severity}] {c.file}:{c.line}  ({c.category})")
        print(indent(c.message))
        if c.suggested_fix:
            print(indent(f"Fix: {c.suggested_fix}"))

    print(f"\nRuff findings on added lines ({len(out.ruff)}):")
    for f in out.ruff:
        print(f"  {f.file}:{f.line}  {f.code}  {f.message}")

    print(f"\nDropped by post-filter ({len(out.dropped)}):")
    for d in out.dropped:
        print(f"  {d.comment.file}:{d.comment.line}  - {d.reason}")

    log = out.log
    print(
        f"\nModel: {log.model} (effort {log.effort})  |  tokens in: {log.input_tokens} new, "
        f"{log.cache_write_tokens} cache write, {log.cache_read_tokens} cache read  |  "
        f"out: {log.output_tokens}  |  cost: ${log.cost_usd or 0:.4f}"
    )
    print(
        f"Time: {time.perf_counter() - start:.1f}s in total, {log.latency_s}s of it waiting "
        "for the LLM (the rest: ruff, tools, loading search models)"
    )
    return 0


if __name__ == "__main__":
    code = main()
    tracing.flush()  # send the trace (if Langfuse keys are set) before exiting
    sys.exit(code)
