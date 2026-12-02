"""Did the needed code reach the reviewer? (M3 step 6, no LLM calls, a few seconds.)

    python -m evals.run_context_check

For every PR in evals/prs/ whose bug lists `needed_chunks` (code outside the diff that a
reviewer must see to catch it), build the related code with each pick strategy and check
whether any needed chunk is in it. Compares "slots" (each query's best first) with "rrf".
"""

import json
from pathlib import Path

from app.db import connect
from app.retrieve.context import build_context

PRS_DIR = Path("evals/prs")
REPO = "marshmallow"
STRATEGIES = ("slots", "rrf")


def main() -> None:
    found = {s: 0 for s in STRATEGIES}
    total = 0
    with connect() as conn:
        for meta_path in sorted(PRS_DIR.glob("pr_*.json")):
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            needed = {c for bug in meta.get("bugs", []) for c in bug.get("needed_chunks", [])}
            if not needed:
                continue
            total += 1
            diff = meta_path.with_suffix(".diff").read_text(encoding="utf-8")
            print(
                f"\n{meta['id']}  needs one of: {', '.join(sorted(n.split('::')[1] for n in needed))}"
            )
            for strategy in STRATEGIES:
                ctx = build_context(conn, REPO, diff, strategy=strategy)
                hit = any(c.id in needed for c in ctx.chunks)
                found[strategy] += hit
                lines = sum(len(c.text.splitlines()) for c in ctx.chunks)
                names = [c.id.split("::")[1] for c in ctx.chunks]
                print(f"  {strategy:5} {'FOUND' if hit else 'miss '}  {lines:3} lines  {names}")
            print(f"  changed: {[c.qualname for c in ctx.changed]}")
            print(f"  queries: {[(q.kind, q.text[:30]) for q in ctx.queries]}")
    print()
    for strategy in STRATEGIES:
        print(f"{strategy:5}: needed code reached the reviewer in {found[strategy]}/{total} PRs")


if __name__ == "__main__":
    main()
