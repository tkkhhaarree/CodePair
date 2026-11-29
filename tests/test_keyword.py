"""Keyword search against the real Postgres from docker compose (skipped if it isn't running).

Uses its own repo name, so it never touches an indexed real repo's rows.
"""

import psycopg
import pytest

from app.db import connect
from app.index.store import init_schema, save_chunks
from app.retrieve.keyword import keyword_search
from app.schemas import CodeChunk, SearchHit

REPO = "__pytest_keyword__"


def chunk(qualname: str, text: str, path: str = "pkg/mod.py") -> CodeChunk:
    return CodeChunk(
        id=f"{path}::{qualname}",
        path=path,
        language="python",
        kind="function",
        qualname=qualname,
        start_line=1,
        end_line=text.count("\n") + 1,
        text=text,
    )


CHUNKS = [
    chunk(
        "register",
        "def register(classname, cls):\n"
        "    # skip a class with the same name from the same module\n"
        "    if classname in _registry and same_module:\n"
        "        return",
        path="pkg/class_registry.py",
    ),
    chunk("get_class", "def get_class(classname):\n    raise RegistryError('not found')"),
    chunk("strip_text", "def strip_text(value):\n    return value.strip()"),
    chunk("unrelated", "def add(a, b):\n    return a + b"),
]


@pytest.fixture
def conn():
    try:
        connection = connect()
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (docker compose up -d)")
    with connection:
        init_schema(connection)
        save_chunks(connection, REPO, CHUNKS)
        yield connection
        connection.execute("DELETE FROM chunks WHERE repo = %s", (REPO,))


def ids(hits: list[SearchHit]) -> list[str]:
    return [h.chunk.id for h in hits]


def test_returns_search_hits_with_full_chunks(conn):
    hits = keyword_search(conn, REPO, "strip whitespace")
    assert ids(hits) == ["pkg/mod.py::strip_text"]
    assert hits[0].chunk == CHUNKS[2]  # every field comes back
    assert hits[0].score > 0


def test_best_match_first(conn):
    hits = keyword_search(conn, REPO, "same module class registry")
    assert ids(hits)[0] == "pkg/class_registry.py::register"
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)


def test_camel_case_name_found_by_its_words(conn):
    assert ids(keyword_search(conn, REPO, "registry error"))[0] == "pkg/mod.py::get_class"


def test_english_word_forms_match(conn):
    # "registered" and "register" have the same stem
    assert "pkg/class_registry.py::register" in ids(keyword_search(conn, REPO, "registered"))


def test_k_limits_the_results(conn):
    assert len(keyword_search(conn, REPO, "def return class", k=2)) == 2


def test_no_match_and_empty_query_give_empty_list(conn):
    assert keyword_search(conn, REPO, "zebra") == []
    assert keyword_search(conn, REPO, "!!!") == []


def test_only_searches_the_given_repo(conn):
    assert keyword_search(conn, "__some_other_repo__", "register") == []
