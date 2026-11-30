"""Vector search against the real Postgres (skipped if it isn't running) and the real model.

Uses its own repo name, so it never touches an indexed real repo's rows.
"""

import psycopg
import pytest

from app.db import connect
from app.index.embed import embed_texts
from app.index.store import embed_text, init_schema, save_chunks
from app.retrieve.vector import vector_search
from app.schemas import CodeChunk, SearchHit

REPO = "__pytest_vector__"


def chunk(qualname: str, text: str) -> CodeChunk:
    return CodeChunk(
        id=f"pkg/mod.py::{qualname}",
        path="pkg/mod.py",
        language="python",
        kind="function",
        qualname=qualname,
        start_line=1,
        end_line=text.count("\n") + 1,
        text=text,
    )


CHUNKS = [
    chunk("clean", "def clean(text):\n    return text.strip()"),
    chunk("open_db", "def open_db(url):\n    return psycopg.connect(url)"),
    chunk("total", "def total(prices):\n    return sum(prices)"),
]
NO_EMBEDDING = chunk("later", "def later():\n    pass")


@pytest.fixture
def conn():
    try:
        connection = connect()
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (docker compose up -d)")
    with connection:
        init_schema(connection)
        save_chunks(connection, REPO, CHUNKS, embed_texts([embed_text(c) for c in CHUNKS]))
        yield connection
        connection.execute("DELETE FROM chunks WHERE repo = %s", (REPO,))


def ids(hits: list[SearchHit]) -> list[str]:
    return [h.chunk.id for h in hits]


def test_finds_by_meaning_without_shared_words(conn):
    # no word of the query appears in clean()'s code
    hits = vector_search(conn, REPO, "remove spaces at both ends", k=1)
    assert ids(hits) == ["pkg/mod.py::clean"]
    assert hits[0].chunk == CHUNKS[0]  # every field comes back


def test_best_match_first_with_similarity_scores(conn):
    hits = vector_search(conn, REPO, "database connection", k=3)
    assert ids(hits)[0] == "pkg/mod.py::open_db"
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(-1.0 <= s <= 1.0 for s in scores)  # cosine similarity range


def test_k_limits_the_results(conn):
    assert len(vector_search(conn, REPO, "anything", k=2)) == 2


def test_chunks_without_embedding_are_skipped(conn):
    with conn.transaction():
        save_chunks(
            conn,
            REPO,
            CHUNKS + [NO_EMBEDDING],
            embed_texts([embed_text(c) for c in CHUNKS]) + [None],
        )
    assert "pkg/mod.py::later" not in ids(vector_search(conn, REPO, "later", k=10))


def test_only_searches_the_given_repo(conn):
    assert vector_search(conn, "__some_other_repo__", "remove spaces") == []
