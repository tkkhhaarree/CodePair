"""Keyword search with Postgres full-text search (M3 step 2).

A query like "duplicate schema name registry" becomes the Postgres query
`duplicate | schema | name | registry` (| = OR): a chunk matches if it has ANY of the words, and
ts_rank scores chunks with more (and rarer) matching words higher. AND would usually match nothing
for a long query.
"""

import re

import psycopg

from app.index.words import searchable
from app.schemas import CodeChunk, SearchHit

# Columns that make up a CodeChunk, for SELECT.
CHUNK_COLUMNS = "id, path, language, kind, qualname, start_line, end_line, text"


def or_query(query: str) -> str:
    """Free text -> a safe Postgres OR query of its words ("" if there are no words).

    Only letters and digits are kept, so characters with a meaning in tsquery syntax
    (& | ! : ( ) ') can't break the query.
    """
    words = re.findall(r"[a-z0-9]+", searchable(query).lower())
    unique = list(dict.fromkeys(words))  # drop repeats, keep order
    return " | ".join(unique)


def keyword_search(conn: psycopg.Connection, repo: str, query: str, k: int = 5) -> list[SearchHit]:
    """The k chunks of this repo that best match the query's words, best first."""
    q = or_query(query)
    if not q:  # no words in the query (or_query gives "", not None)
        return []

    sql = f"""
        SELECT {CHUNK_COLUMNS},
               ts_rank(tsv, to_tsquery('english', %(q)s)) AS score
        FROM chunks
        WHERE repo = %(repo)s
          AND tsv @@ to_tsquery('english', %(q)s)
        ORDER BY score DESC
        LIMIT %(k)s
    """
    rows = conn.execute(sql, {"q": q, "repo": repo, "k": k}).fetchall()

    hits = []
    for row in rows:
        score = row.pop("score")  # the rest of the row is exactly a CodeChunk's fields
        hits.append(SearchHit(chunk=CodeChunk(**row), score=score))
    return hits
