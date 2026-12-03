"""Repo tools for agents (M4 step 1)."""

import psycopg
import pytest

from app.db import connect
from app.index.store import init_schema, save_chunks
from app.schemas import CodeChunk
from app.tools.repo import MAX_RESULT_LINES, RepoTools, format_chunks, slice_lines

REPO = "__pytest_tools__"
TEXT = "a = 1\nb = 2\nc = 3\nd = 4\ne = 5"


# --- slice_lines (yours) ---


def test_slice_lines_middle():
    assert slice_lines(TEXT, 2, 3) == "    2 | b = 2\n    3 | c = 3"


def test_slice_lines_to_the_end():
    assert slice_lines(TEXT, 4, None) == "    4 | d = 4\n    5 | e = 5"


def test_slice_lines_clamps_out_of_range():
    assert slice_lines(TEXT, 0, 99) == slice_lines(TEXT, 1, None)
    assert slice_lines(TEXT, 5, 99) == "    5 | e = 5"


def test_slice_lines_caps_length():
    long_text = "\n".join(f"x{i}" for i in range(1, 1001))
    out = slice_lines(long_text, 1, None).split("\n")
    assert len(out) == MAX_RESULT_LINES
    assert out[0] == "    1 | x1"


# --- format_chunks ---


def chunk(path: str, qualname: str, text: str, start: int = 1) -> CodeChunk:
    return CodeChunk(
        id=f"{path}::{qualname}",
        path=path,
        language="python",
        kind="function",
        qualname=qualname,
        start_line=start,
        end_line=start + text.count("\n"),
        text=text,
    )


def test_format_chunks_empty():
    assert format_chunks([], "usages of 'x'") == "No usages of 'x' found."


def test_format_chunks_header_and_numbers():
    out = format_chunks([chunk("pkg/a.py", "f", "def f():\n    pass", start=10)], "x")
    assert out.startswith("--- pkg/a.py lines 10-11 (f) ---")
    assert "   11 |     pass" in out


def test_format_chunks_caps_and_says_so():
    big = [chunk("pkg/a.py", f"f{i}", "\n".join(["x"] * 90)) for i in range(5)]
    out = format_chunks(big, "x")
    assert out.count("--- pkg/a.py") == 2  # 2 x 91 lines fit in 200, a third doesn't
    assert out.endswith("[3 more not shown; narrow the query]")


# --- RepoTools (real Postgres) ---

CHUNKS = [
    chunk("pkg/registry.py", "register", "def register(name, cls):\n    _registry[name] = cls"),
    chunk("pkg/schema.py", "Schema.from_dict", "def from_dict(f):\n    register('X', f)", 5),
    chunk("tests/test_registry.py", "test_register", "def test_register():\n    register('A', 1)"),
]


@pytest.fixture
def tools(tmp_path):
    try:
        connection = connect()
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (docker compose up -d)")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "registry.py").write_text(TEXT, encoding="utf-8")
    with connection:
        init_schema(connection)
        save_chunks(connection, REPO, CHUNKS)
        yield RepoTools(connection, REPO, tmp_path)
        connection.execute("DELETE FROM chunks WHERE repo = %s", (REPO,))


def test_read_file(tools):
    out = tools.read_file("pkg/registry.py", 2, 2)
    assert out == "--- pkg/registry.py (PR version) ---\n    2 | b = 2"


def test_read_file_refuses_paths_outside_the_repo(tools):
    assert tools.read_file("../secrets.env").startswith("Refused")
    assert tools.read_file("pkg/../../x.py").startswith("Refused")


def test_read_file_missing(tools):
    assert tools.read_file("pkg/nope.py") == "No such file: 'pkg/nope.py'."


def test_find_definition(tools):
    out = tools.find_definition("register")
    assert "(register) ---" in out
    assert "from_dict" not in out


def test_find_usages_source_before_tests(tools):
    out = tools.find_usages("register")
    assert out.index("Schema.from_dict") < out.index("test_register")


def test_get_tests_for(tools):
    out = tools.get_tests_for("register")
    assert "test_register" in out
    assert "from_dict" not in out


@pytest.mark.parametrize("bad", ["register()", "a b", "x' OR '1", ""])
def test_names_must_be_identifiers(tools, bad):
    assert tools.find_definition(bad).startswith("Not a valid name")
    assert tools.find_usages(bad).startswith("Not a valid name")
    assert tools.get_tests_for(bad).startswith("Not a valid name")


def test_search_code_empty_query(tools):
    assert tools.search_code("  ") == "Empty query."
