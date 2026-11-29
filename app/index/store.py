"""Save chunks in Postgres (M3 step 2).

One table, `chunks`, one row per chunk. Several repos can share it (the `repo` column).
`tsv` is the full-text index of the chunk: Postgres fills it in by itself from `search_text`
(a GENERATED column), and a GIN index makes word lookups fast (= an index on a Mongo text field).
"""

import psycopg

from app.index.words import searchable
from app.schemas import CodeChunk

SCHEMA = """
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
"""

INSERT = """
INSERT INTO chunks (repo, id, path, language, kind, qualname, start_line, end_line, text, search_text)
VALUES (%(repo)s, %(id)s, %(path)s, %(language)s, %(kind)s, %(qualname)s,
        %(start_line)s, %(end_line)s, %(text)s, %(search_text)s)
"""


def init_schema(conn: psycopg.Connection) -> None:
    """Create the table and index if they don't exist yet (safe to run every time)."""
    conn.execute(SCHEMA)


def search_text(chunk: CodeChunk) -> str:
    """What full-text search looks at: file path + full name + code, with names split into words."""
    return searchable(f"{chunk.path} {chunk.qualname}\n{chunk.text}")


def save_chunks(conn: psycopg.Connection, repo: str, chunks: list[CodeChunk]) -> None:
    """Replace all of this repo's chunks, in one transaction (all or nothing)."""
    rows = [
        {**chunk.model_dump(), "repo": repo, "search_text": search_text(chunk)} for chunk in chunks
    ]
    with conn.transaction():
        conn.execute("DELETE FROM chunks WHERE repo = %s", (repo,))
        with conn.cursor() as cur:
            cur.executemany(INSERT, rows)
