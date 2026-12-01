"""search() in every mode, against the real Postgres (skipped if it isn't running)."""

import psycopg
import pytest

from app.db import connect
from app.index.embed import embed_texts
from app.index.store import embed_text, init_schema, save_chunks
from app.retrieve.search import MODES, search
from app.schemas import CodeChunk

REPO = "__pytest_search__"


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
    chunk("clean", "def clean(text):\n    # strip whitespace\n    return text.strip()"),
    chunk("open_db", "def open_db(url):\n    return psycopg.connect(url)"),
    chunk("total", "def total(prices):\n    return sum(prices)"),
]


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


@pytest.mark.parametrize("mode", MODES)
def test_every_mode_finds_the_matching_chunk(conn, mode):
    hits = search(conn, REPO, "strip whitespace", k=2, mode=mode)
    assert hits[0].chunk.qualname == "clean"
    assert len(hits) <= 2


@pytest.mark.parametrize("mode", ["hybrid", "rerank"])
def test_merged_modes_have_no_duplicates(conn, mode):
    hits = search(conn, REPO, "strip whitespace", k=5, mode=mode)
    ids = [h.chunk.id for h in hits]
    assert len(ids) == len(set(ids))
