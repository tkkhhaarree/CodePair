"""Retrieval eval (M3 step 5): how often does search put a needed chunk in the top 5?

    python -m evals.run_retrieval_eval --label m3-step5
    python -m evals.run_retrieval_eval --label try --modes keyword hybrid

The test set is evals/retrieval/queries.json: each query has a type (name / code / english)
and the chunk ids that count as a right answer ("needed"; any one of them is enough).
Query types match what will really be sent:
  name     a name taken from a diff (step 6 keyword queries)
  code     a changed line that uses something (step 6 vector query)
  english  what the M4 agent may type into its search_code tool

For every mode (keyword, vector, hybrid, rerank) and query: run search(k=5), find the rank of
the first needed chunk. Report recall@5 per mode and query type, mean rank of the hits, and time
per query (models loaded before timing). Saved to docs/eval/retrieval_<date>_<label>.md and .json.
This scores SEARCH alone; step 6 scores search + reviewer together.
"""

import argparse
import json
import time
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from app.db import connect
from app.index.embed import embed_query
from app.retrieve.rerank import _model as reranker_model
from app.retrieve.search import MODES, search
from evals.metrics import mean, p95, recall

QUERIES_PATH = Path("evals/retrieval/queries.json")
REPORT_DIR = Path("docs/eval")
REPO = "marshmallow"
K = 5
TYPES = ("name", "code", "english")


@dataclass
class QueryResult:
    id: str
    type: str
    query: str
    mode: str
    rank: int | None  # 1-based rank of the first needed chunk in the top K; None = missed
    top_ids: list[str]
    seconds: float


def first_hit_rank(hit_ids: list[str], needed: set[str]) -> int | None:
    """Rank (from 1) of the first id in hit_ids that is in needed; None if none is."""
    for i, hit_id in enumerate(hit_ids):
        if hit_id in needed:
            return i + 1
    return None


def load_queries(path: Path = QUERIES_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_labels(conn, queries: list[dict]) -> None:
    """Stop early if a 'needed' id isn't in the index (a typo in the labels, or a stale index)."""
    ids = {row["id"] for row in conn.execute("SELECT id FROM chunks WHERE repo = %s", (REPO,))}
    if not ids:
        raise SystemExit(f"repo '{REPO}' is not indexed: python -m app.index.build <path>")
    unknown = [(q["id"], n) for q in queries for n in q["needed"] if n not in ids]
    if unknown:
        raise SystemExit(f"needed ids not in the index: {unknown}")


def warm_up() -> None:
    """Load both models now, so the timings below are per-query search time only."""
    embed_query("warm up")
    reranker_model()


def run(conn, queries: list[dict], modes: list[str]) -> list[QueryResult]:
    results = []
    for mode in modes:
        for q in queries:
            start = time.perf_counter()
            hits = search(conn, REPO, q["query"], k=K, mode=mode)
            seconds = time.perf_counter() - start
            top_ids = [h.chunk.id for h in hits]
            rank = first_hit_rank(top_ids, set(q["needed"]))
            results.append(
                QueryResult(q["id"], q["type"], q["query"], mode, rank, top_ids, seconds)
            )
            print(f"{mode:8} {q['id']}  {'#' + str(rank) if rank else 'miss':5} {seconds:5.2f}s")
    return results


def summarise(results: list[QueryResult], modes: list[str]) -> dict:
    summary = {}
    for mode in modes:
        rows = [r for r in results if r.mode == mode]
        per_type = {}
        for t in (*TYPES, "all"):
            group = [r for r in rows if t == "all" or r.type == t]
            hits = sum(1 for r in group if r.rank is not None)
            per_type[t] = {"hits": hits, "total": len(group), "recall": recall(hits, len(group))}
        summary[mode] = {
            "by_type": per_type,
            "mean_rank_of_hits": mean([r.rank for r in rows if r.rank is not None]),
            "seconds_mean": mean([r.seconds for r in rows]),
            "seconds_p95": p95([r.seconds for r in rows]),
        }
    return summary


def _cell(d: dict) -> str:
    if d["recall"] is None:
        return "n/a"
    return f"{d['recall']:.0%} ({d['hits']}/{d['total']})"


def render_markdown(label: str, results: list[QueryResult], summary: dict, modes: list[str]) -> str:
    lines = [
        f"# Retrieval eval: {label} ({date.today().isoformat()})",
        "",
        (
            f"Repo `{REPO}`, {len({r.id for r in results})} queries from "
            f"`{QUERIES_PATH.as_posix()}`. Hit = a needed chunk in the top {K}. "
            "Time = search only (models loaded first)."
        ),
        "",
        f"| Mode | {' | '.join(TYPES)} | all | mean rank of hits | s/query (mean, p95) |",
        "|---|" + "---|" * (len(TYPES) + 3),
    ]
    for mode in modes:
        s = summary[mode]
        cells = " | ".join(_cell(s["by_type"][t]) for t in TYPES)
        rank = "n/a" if s["mean_rank_of_hits"] is None else f"{s['mean_rank_of_hits']:.1f}"
        lines.append(
            f"| {mode} | {cells} | **{_cell(s['by_type']['all'])}** | {rank} | "
            f"{s['seconds_mean']:.2f}, {s['seconds_p95']:.2f} |"
        )
    lines += ["", "## Per query (rank of the first needed chunk, '-' = not in top 5)", ""]
    lines.append(f"| id | type | query | {' | '.join(modes)} |")
    lines.append("|---|---|---|" + "---|" * len(modes))
    by_id: dict[str, dict[str, QueryResult]] = {}
    for r in results:
        by_id.setdefault(r.id, {})[r.mode] = r
    for qid, per_mode in by_id.items():
        first = next(iter(per_mode.values()))
        query = first.query if len(first.query) <= 60 else first.query[:57] + "..."
        ranks = " | ".join(str(per_mode[m].rank or "-") for m in modes)
        lines.append(f"| {qid} | {first.type} | `{query}` | {ranks} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Score code search on evals/retrieval/.")
    parser.add_argument("--label", required=True, help="name of this run, e.g. m3-step5")
    parser.add_argument("--modes", nargs="*", choices=MODES, default=list(MODES))
    args = parser.parse_args()

    queries = load_queries()
    with connect() as conn:
        check_labels(conn, queries)
        print("loading models...")
        warm_up()
        results = run(conn, queries, args.modes)
    summary = summarise(results, args.modes)
    report = render_markdown(args.label, results, summary, args.modes)
    print()
    print(report.split("## Per query")[0])

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    base = REPORT_DIR / f"retrieval_{date.today().isoformat()}_{args.label}"
    base.with_suffix(".md").write_text(report, encoding="utf-8")
    raw = {"label": args.label, "summary": summary, "results": [asdict(r) for r in results]}
    base.with_suffix(".json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    print(f"saved {base}.md and .json")


if __name__ == "__main__":
    main()
