"""Save chunks in Postgres (M3 steps 2-3).

One table, `chunks`, one row per chunk. Several repos can share it (the `repo` column).
- `tsv` is the full-text index of the chunk: Postgres fills it in by itself from `search_text`
  (a GENERATED column), and a GIN index makes word lookups fast (= an index on a Mongo text field).
- `embedding` is the chunk's vector (pgvector type). An HNSW index makes "nearest vectors"
  lookups fast without comparing the query with every row.
"""

import numpy as np
import psycopg

from app.index.embed import EMBEDDING_DIM
from app.index.words import searchable
from app.schemas import CodeChunk

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS chunks (
    repo        text NOT NULL,
    id          text NOT NULL,
    path        text NOT NULL,
    language    text NOT NULL,
    kind        text NOT NULL,
    qualname    text NOT NULL,
    start_line  int  NOT NULL,
    end_line    int  NOT NULL,
    text        text NOT NULL,
    search_text text NOT NULL,
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', search_text)) STORED,
    PRIMARY KEY (repo, id)
);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING GIN (tsv);
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS embedding vector({EMBEDDING_DIM});
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
"""

INSERT = """
INSERT INTO chunks (repo, id, path, language, kind, qualname, start_line, end_line, text,
                    search_text, embedding)
VALUES (%(repo)s, %(id)s, %(path)s, %(language)s, %(kind)s, %(qualname)s,
        %(start_line)s, %(end_line)s, %(text)s, %(search_text)s, %(embedding)s)
"""


def init_schema(conn: psycopg.Connection) -> None:
    """Create the table and index if they don't exist yet (safe to run every time)."""
    conn.execute(SCHEMA)


def search_text(chunk: CodeChunk) -> str:
    """What full-text search looks at: file path + full name + code, with names split into words."""
    return searchable(f"{chunk.path} {chunk.qualname}\n{chunk.text}")


def embed_text(chunk: CodeChunk) -> str:
    """What the embedding model reads: file path + full name + code (names kept as written)."""
    return f"{chunk.path} {chunk.qualname}\n{chunk.text}"


def _vector(embeddings: list[list[float] | None] | None, i: int) -> np.ndarray | None:
    if embeddings is None or embeddings[i] is None:
        return None
    return np.array(embeddings[i])  # pgvector's psycopg adapter sends numpy arrays as vectors


def save_chunks(
    conn: psycopg.Connection,
    repo: str,
    chunks: list[CodeChunk],
    embeddings: list[list[float] | None] | None = None,
) -> None:
    """Replace all of this repo's chunks, in one transaction (all or nothing).

    embeddings[i] is the vector of chunks[i]. A missing vector (no list, or None for one chunk)
    leaves the column empty (NULL): that chunk is then found by keyword search only.
    """
    if embeddings is not None and len(embeddings) != len(chunks):
        raise ValueError(f"{len(chunks)} chunks but {len(embeddings)} embeddings")
    rows = [
        {
            **chunk.model_dump(),
            "repo": repo,
            "search_text": search_text(chunk),
            "embedding": _vector(embeddings, i),
        }
        for i, chunk in enumerate(chunks)
    ]
    with conn.transaction():
        conn.execute("DELETE FROM chunks WHERE repo = %s", (repo,))
        with conn.cursor() as cur:
            cur.executemany(INSERT, rows)
