"""Related-code context (M3 step 6). Pure functions first, then lookups on the real Postgres."""

import psycopg
import pytest

from app.db import connect
from app.diff import parse_diff
from app.index.store import init_schema, save_chunks
from app.languages import PYTHON
from app.retrieve.context import (
    Query,
    build_context,
    build_queries,
    changed_line_numbers,
    chunk_count,
    definitions,
    identifiers,
    is_test_path,
    pick,
    short_name,
    source_files,
    usages,
)
from app.schemas import CodeChunk, SearchHit

REPO = "__pytest_context__"


def chunk(path: str, qualname: str, text: str, start: int = 1, kind: str = "function") -> CodeChunk:
    return CodeChunk(
        id=f"{path}::{qualname}",
        path=path,
        language="python",
        kind=kind,
        qualname=qualname,
        start_line=start,
        end_line=start + text.count("\n"),
        text=text,
    )


# --- identifiers (yours) ---


def test_identifiers_in_order_once_without_reserved():
    lines = ["result = set_value(data, key)", "return set_value(data, other) if key else None"]
    assert identifiers(lines, PYTHON.reserved_words) == [
        "result",
        "set_value",
        "data",
        "key",
        "other",
    ]


def test_identifiers_skips_builtins_and_self():
    assert identifiers(["self.items = list(len(x))"], PYTHON.reserved_words) == ["items", "x"]


def test_identifiers_empty():
    assert identifiers([], PYTHON.reserved_words) == []


# --- pure helpers ---


def test_short_name():
    assert short_name("Schema.from_dict") == "from_dict"
    assert short_name("get_class#2") == "get_class"
    assert short_name("register") == "register"


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("tests/test_schema.py", True),
        ("src/pkg/tests/helpers.py", True),
        ("src/pkg/test_utils.py", True),
        ("src/pkg/utils_test.py", True),
        ("conftest.py", True),
        ("src/pkg/schema.py", False),
        ("src/pkg/testing_tools.py", False),
        ("README.md", False),  # no language entry
    ],
)
def test_is_test_path(path, expected):
    assert is_test_path(path) is expected


DIFF = """\
diff --git a/pkg/cart.py b/pkg/cart.py
--- a/pkg/cart.py
+++ b/pkg/cart.py
@@ -1,4 +1,4 @@
 def apply_discount(price, pct):
-    return price - price * pct / 100
+    return round_money(price - price * pct)


diff --git a/tests/test_cart.py b/tests/test_cart.py
--- a/tests/test_cart.py
+++ b/tests/test_cart.py
@@ -1,2 +1,3 @@
 def test_discount():
     assert apply_discount(100, 10) == 90
+    assert FakeCart().total() == 0
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1 +1 @@
-Old title
+New title
"""


def test_source_files_drops_tests_and_unknown_languages():
    assert [f.path for f in source_files(parse_diff(DIFF))] == ["pkg/cart.py"]


def test_changed_line_numbers_uses_old_side():
    # line 2 is removed; the added line has no old number, so it anchors to line 2 as well
    assert changed_line_numbers(parse_diff(DIFF)[0]) == [2]


def test_changed_line_numbers_added_at_hunk_start():
    diff = "--- a/m.py\n+++ b/m.py\n@@ -5,2 +5,3 @@\n+import os\n x = 1\n y = 2\n"
    assert changed_line_numbers(parse_diff(diff)[0]) == [5]


def test_build_queries_priority_and_filters():
    files = source_files(parse_diff(DIFF))
    changed = [chunk("pkg/cart.py", "apply_discount", "def apply_discount(price, pct): ...")]
    defined = {"apply_discount", "round_money", "FakeCart"}
    queries = build_queries(files, changed, defined)
    assert [(q.kind, q.text) for q in queries[:2]] == [
        ("used_name", "round_money"),  # defined in the repo; price/pct are not
        ("own_name", "apply_discount"),
    ]
    assert queries[2].kind == "changed_code"
    assert "round_money(price - price * pct)" in queries[2].text
    assert all(q.text != "FakeCart" for q in queries)  # only in the skipped test file


# --- pick ---


def hits(*chunks: CodeChunk) -> list[SearchHit]:
    return [SearchHit(chunk=c, score=1.0) for c in chunks]


A = chunk("m.py", "a", "a\na")  # 2 lines each
B = chunk("m.py", "b", "b\nb")
C = chunk("m.py", "c", "c\nc")
D = chunk("m.py", "d", "d\nd")


def test_pick_slots_gives_every_query_its_best_first():
    lists = [hits(A, B), hits(A, B), hits(C, D)]  # the first two agree; C is only #1 of list 3
    assert [c.qualname for c in pick(lists, exclude=set(), budget=4, strategy="slots")] == [
        "a",
        "b",
    ]
    assert [c.qualname for c in pick(lists, exclude=set(), budget=6, strategy="slots")] == [
        "a",
        "b",
        "c",
    ]


def test_pick_rrf_lets_agreement_win():
    lists = [hits(A, B), hits(A, B), hits(C, D)]
    assert [c.qualname for c in pick(lists, exclude=set(), budget=4, strategy="rrf")] == ["a", "b"]


def test_pick_skips_excluded_and_respects_budget():
    big = chunk("m.py", "big", "\n".join(["x"] * 10))
    chosen = pick([hits(A, big, B)], exclude={A.id}, budget=5)
    assert [c.qualname for c in chosen] == ["b"]


# --- lookups, on the real Postgres ---

SRC = "pkg/registry.py"
CHUNKS = [
    chunk(SRC, "register", "def register(name, cls):\n    _registry[name] = cls", start=1),
    chunk(SRC, "Store.register", "def register(self, item):\n    self.items.append(item)", 4),
    chunk(SRC, "get_class", "def get_class(name):\n    return _registry[name]", 7),
    chunk(
        "pkg/schema.py",
        "Schema.from_dict",
        "def from_dict(fields, name):\n    cls = type(name, (), fields)\n"
        "    register(name, cls)\n    return cls",
        1,
    ),
    chunk(
        "tests/test_registry.py",
        "test_register",
        "def test_register():\n    register('A', A)\n    assert get_class('A') is A",
        1,
    ),
    chunk(SRC, "registered_names", "def registered_names():\n    return list(_registry)", 10),
]


@pytest.fixture
def conn():
    try:
        connection = connect()
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (docker compose up -d)")
    with connection:
        init_schema(connection)
        save_chunks(connection, REPO, CHUNKS)  # no embeddings: vector search finds nothing
        yield connection
        connection.execute("DELETE FROM chunks WHERE repo = %s", (REPO,))


def test_definitions_finds_functions_and_methods_by_name(conn):
    found = {h.chunk.qualname for h in definitions(conn, REPO, "register")}
    assert found == {"register", "Store.register"}  # not registered_names, not callers


def test_usages_whole_word_source_first(conn):
    found = [h.chunk.qualname for h in usages(conn, REPO, "register")]
    # whole word only: `registered_names` doesn't count; source before tests
    assert "registered_names" not in found
    assert found.index("Schema.from_dict") < found.index("test_register")


def test_chunk_count_whole_word(conn):
    assert chunk_count(conn, REPO, "get_class") == 2  # its definition + the test
    assert chunk_count(conn, REPO, "nothing_like_this") == 0


def test_build_context_brings_the_definition(conn):
    diff = (
        "--- a/pkg/schema.py\n+++ b/pkg/schema.py\n@@ -1,4 +1,4 @@\n"
        " def from_dict(fields, name):\n     cls = type(name, (), fields)\n"
        "-    register(name, cls)\n+    register(name.lower(), cls)\n     return cls\n"
    )
    ctx = build_context(conn, REPO, diff)
    assert [c.qualname for c in ctx.changed] == ["Schema.from_dict"]
    assert ctx.queries[0] == Query("used_name", "register")
    assert ctx.chunks[0].qualname in {"register", "Store.register"}
    assert all(c.qualname != "Schema.from_dict" for c in ctx.chunks)  # never the changed chunk
