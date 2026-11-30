"""Search an indexed repo from the command line.

Run:  python -m app.retrieve "duplicate schema name registry"             (keyword search)
      python -m app.retrieve "strip whitespace" --mode vector             (vector search)
      python -m app.retrieve "strip whitespace" --repo marshmallow -k 10
"""

import argparse

from app.db import connect
from app.retrieve.keyword import keyword_search
from app.retrieve.vector import vector_search


def main() -> None:
    parser = argparse.ArgumentParser(description="Search an indexed repo.")
    parser.add_argument("query")
    parser.add_argument("--repo", default="marshmallow")
    parser.add_argument("-k", type=int, default=5, help="how many results")
    parser.add_argument("--mode", choices=["keyword", "vector"], default="keyword")
    args = parser.parse_args()

    with connect() as conn:
        search = vector_search if args.mode == "vector" else keyword_search
        hits = search(conn, args.repo, args.query, args.k)
    if not hits:
        print("no matches")
    for rank, hit in enumerate(hits, start=1):
        c = hit.chunk
        first_line = c.text.splitlines()[0] if c.text else ""
        print(f"{rank}. {hit.score:.3f}  {c.id}  (lines {c.start_line}-{c.end_line})")
        print(f"      {first_line[:90]}")


if __name__ == "__main__":
    main()
