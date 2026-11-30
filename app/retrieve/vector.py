"""Vector search with pgvector (M3 step 3): find chunks whose meaning is closest to the query.

The query is embedded with the same model as the chunks. pgvector's `<=>` operator gives the
cosine DISTANCE between two vectors: 0 = same direction (same meaning), up to 2 = opposite.
Smallest distance first = closest meaning first. We report score = 1 - distance (cosine
similarity, higher = better), like keyword search's "higher = better".
"""

import numpy as np
import psycopg

from app.index.embed import embed_query
from app.retrieve.keyword import CHUNK_COLUMNS
from app.schemas import CodeChunk, SearchHit


def vector_search(conn: psycopg.Connection, repo: str, query: str, k: int = 5) -> list[SearchHit]:
    """The k chunks of this repo whose embeddings are closest to the query's, best first."""
    query_vec = embed_query(query)

    sql = f"""
    SELECT {CHUNK_COLUMNS}, 1-(embedding <=> %(v)s) AS score 
    FROM chunks WHERE repo = %(repo)s AND embedding IS NOT NULL 
    ORDER BY (embedding <=> %(v)s) LIMIT %(k)s;
    """
    result_rows = conn.execute(sql, {"v": np.array(query_vec), "repo": repo, "k": k}).fetchall()
    search_hits = []
    for row in result_rows:
        score = row.pop("score")
        hit = SearchHit(chunk=CodeChunk(**row), score=score)
        search_hits.append(hit)

    return search_hits
