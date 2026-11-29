"""Index a repo: chunk it and save the chunks in Postgres.

Run:  python -m app.index.build D:\\marshmallow            (repo name = folder name)
      python -m app.index.build D:\\marshmallow --repo demo
Running it again replaces that repo's chunks.
"""

import argparse
import time
from pathlib import Path

from app.db import connect
from app.index.chunk import chunk_repo
from app.index.store import init_schema, save_chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Chunk a git repo and save it in Postgres.")
    parser.add_argument("root", type=Path, help="the repo folder")
    parser.add_argument("--repo", help="name to store it under (default: the folder name)")
    args = parser.parse_args()
    repo = args.repo or args.root.resolve().name

    start = time.perf_counter()
    chunks = chunk_repo(args.root)
    with connect() as conn:
        init_schema(conn)
        save_chunks(conn, repo, chunks)
    print(f"indexed {len(chunks)} chunks of '{repo}' in {time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()
