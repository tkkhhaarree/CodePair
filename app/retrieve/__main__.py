"""Search an indexed repo from the command line.

Run:  python -m app.retrieve "duplicate schema name registry"             (keyword + vector, reranked)
      python -m app.retrieve "strip whitespace" --mode hybrid             (keyword + vector, RRF only)
      python -m app.retrieve "strip whitespace" --mode keyword            (or vector)
      python -m app.retrieve "strip whitespace" --repo marshmallow -k 10
"""

import argparse
import time

from app.db import connect
from app.retrieve.search import MODES, search


def main() -> None:
    parser = argparse.ArgumentParser(description="Search an indexed repo.")
    parser.add_argument("query")
    parser.add_argument("--repo", default="marshmallow")
    parser.add_argument("-k", type=int, default=5, help="how many results")
    parser.add_argument("--mode", choices=MODES, default="rerank")
    args = parser.parse_args()

    start = time.perf_counter()
    with connect() as conn:
        hits = search(conn, args.repo, args.query, args.k, args.mode)
    seconds = time.perf_counter() - start
    if not hits:
        print("no matches")
    for rank, hit in enumerate(hits, start=1):
        c = hit.chunk
        first_line = c.text.splitlines()[0] if c.text else ""
        print(f"{rank}. {hit.score:.3f}  {c.id}  (lines {c.start_line}-{c.end_line})")
        print(f"      {first_line[:90]}")
    print(f"({args.mode}, {seconds:.1f} s including model loading)")


if __name__ == "__main__":
    main()
