"""One entry point for code search, with four modes (M3 step 4).

keyword  full-text search only (names, exact words)
vector   embedding search only (meaning)
hybrid   both, merged with RRF
rerank   both, merged, then EVERY merged candidate rescored by the cross-encoder (default)

The four modes exist so step 5 can measure each one (recall@5) on the same queries.
"""

from typing import Literal

import psycopg

from app.retrieve.hybrid import rrf_merge
from app.retrieve.keyword import keyword_search
from app.retrieve.rerank import rerank
from app.retrieve.vector import vector_search
from app.schemas import SearchHit

Mode = Literal["keyword", "vector", "hybrid", "rerank"]
MODES: tuple[Mode, ...] = ("keyword", "vector", "hybrid", "rerank")
CANDIDATES = 20  # results taken from EACH search before merging (up to 40, fewer after dedup)


def search(
    conn: psycopg.Connection, repo: str, query: str, k: int = 5, mode: Mode = "rerank"
) -> list[SearchHit]:
    """Top k chunks of this repo for the query, best first."""
    if mode == "keyword":
        return keyword_search(conn, repo, query, k)
    if mode == "vector":
        return vector_search(conn, repo, query, k)
    merged = rrf_merge(
        [
            keyword_search(conn, repo, query, CANDIDATES),
            vector_search(conn, repo, query, CANDIDATES),
        ]
    )
    if mode == "hybrid":
        return merged[:k]
    return rerank(query, merged, k)
