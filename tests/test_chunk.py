import subprocess
from pathlib import Path

import pytest

from app.index.chunk import WINDOW_LINES, chunk_file, chunk_repo, list_files
from app.languages import language_for

SOURCE = '''\
"""Module doc."""
import os

LIMIT = 10


@decorator
def top(a, b):
    """Add."""

    def helper():
        return 1

    return a + b + helper()


class Base:
    pass


class Field(Base):
    """A field."""

    default = None

    def __init__(self, x):
        self.x = x

    @property
    def value(self):
        return self.x

    class Meta:
        ordered = True

        def describe(self):
            return "meta"
'''


def by_id(chunks):
    return {c.id: c for c in chunks}


# ---------- chunk_file: Python ----------


def test_one_chunk_per_function_method_and_class():
    ids = set(by_id(chunk_file("pkg/mod.py", SOURCE)))
    assert ids == {
        "pkg/mod.py::<module>",
        "pkg/mod.py::top",
        "pkg/mod.py::Base",
        "pkg/mod.py::Field",
        "pkg/mod.py::Field.__init__",
        "pkg/mod.py::Field.value",
        "pkg/mod.py::Field.Meta",
        "pkg/mod.py::Field.Meta.describe",
    }


def test_kinds_and_language():
    chunks = by_id(chunk_file("pkg/mod.py", SOURCE))
    assert chunks["pkg/mod.py::<module>"].kind == "module"
    assert chunks["pkg/mod.py::top"].kind == "function"
    assert chunks["pkg/mod.py::Field"].kind == "class"
    assert chunks["pkg/mod.py::Field.value"].kind == "method"
    assert {c.language for c in chunks.values()} == {"python"}


def test_nested_function_stays_inside_its_parent():
    chunks = by_id(chunk_file("pkg/mod.py", SOURCE))
    assert "def helper():" in chunks["pkg/mod.py::top"].text
    assert not any("helper" in cid for cid in chunks)


def test_function_includes_decorator_and_line_numbers():
    top = by_id(chunk_file("pkg/mod.py", SOURCE))["pkg/mod.py::top"]
    assert top.text.startswith("@decorator\ndef top(a, b):")
    assert (top.start_line, top.end_line) == (7, 14)  # decorator line to last line


def test_method_starts_with_its_class_line():
    value = by_id(chunk_file("pkg/mod.py", SOURCE))["pkg/mod.py::Field.value"]
    assert value.text == (
        "class Field(Base):\n    @property\n    def value(self):\n        return self.x"
    )
    assert (value.start_line, value.end_line) == (29, 31)


def test_nested_class_method_has_all_class_lines():
    describe = by_id(chunk_file("pkg/mod.py", SOURCE))["pkg/mod.py::Field.Meta.describe"]
    assert describe.text.startswith(
        "class Field(Base):\n    class Meta:\n        def describe(self):"
    )


def test_class_chunk_is_an_outline():
    field = by_id(chunk_file("pkg/mod.py", SOURCE))["pkg/mod.py::Field"].text
    assert '"""A field."""' in field
    assert "default = None" in field
    assert "def __init__(self, x): ..." in field
    assert "@property\n    def value(self): ..." in field
    assert "class Meta: ..." in field
    assert "self.x = x" not in field  # method bodies are left out


def test_module_chunk_is_an_outline():
    module = by_id(chunk_file("pkg/mod.py", SOURCE))["pkg/mod.py::<module>"].text
    assert "import os" in module
    assert "LIMIT = 10" in module
    assert "def top(a, b): ..." in module
    assert "class Field(Base): ..." in module
    assert "return a + b" not in module


def test_file_with_only_imports_gives_just_a_module_chunk():
    chunks = chunk_file("pkg/__init__.py", "from .mod import top\n")
    assert [c.id for c in chunks] == ["pkg/__init__.py::<module>"]


def test_empty_file_gives_no_chunks():
    assert chunk_file("pkg/empty.py", "") == []


def test_non_ascii_text_keeps_offsets_right():
    source = 'NAME = "café"\n\n\ndef f():\n    return "ü"\n'
    f = by_id(chunk_file("m.py", source))["m.py::f"]
    assert f.text == 'def f():\n    return "ü"'


def test_broken_code_still_chunks():
    # tree-sitter recovers from syntax errors instead of failing the whole file
    chunks = by_id(chunk_file("m.py", "def ok():\n    return 1\n\n\ndef broken(:\n    pass\n"))
    assert "m.py::ok" in chunks


# ---------- chunk_file: fallback for languages with no entry ----------


def test_unknown_language_uses_line_windows():
    source = "".join(f"line {i}\n" for i in range(1, WINDOW_LINES + 11))
    chunks = chunk_file("notes/readme.txt", source)
    assert [(c.start_line, c.end_line) for c in chunks] == [
        (1, WINDOW_LINES),
        (WINDOW_LINES + 1, WINDOW_LINES + 10),
    ]
    assert {c.kind for c in chunks} == {"window"}
    assert {c.language for c in chunks} == {"text"}
    assert chunks[0].id == f"notes/readme.txt::lines 1-{WINDOW_LINES}"


def test_language_for():
    assert language_for("a/b.py").name == "python"
    assert language_for("a/B.PY").name == "python"
    assert language_for("a/b.js") is None


# ---------- list_files / chunk_repo on a small real git repo ----------


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A tiny git repo: two Python files in different folders, a README, an ignored file and a
    binary file."""
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "core.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tool.py").write_text(
        "class T:\n    def run(self):\n        pass\n", encoding="utf-8"
    )
    (tmp_path / "README.md").write_text("# Demo\n", encoding="utf-8")
    (tmp_path / "logo.bin").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe\x00")
    (tmp_path / ".gitignore").write_text("ignored.py\n", encoding="utf-8")
    (tmp_path / "ignored.py").write_text("def hidden():\n    pass\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    return tmp_path


def test_list_files_uses_git_and_known_languages(repo):
    assert sorted(list_files(repo)) == ["lib/core.py", "tool.py"]


def test_list_files_can_include_unknown(repo):
    assert sorted(list_files(repo, include_unknown=True)) == [
        ".gitignore",
        "README.md",
        "lib/core.py",
        "logo.bin",
        "tool.py",
    ]


def test_chunk_repo_chunks_every_known_file(repo):
    ids = {c.id for c in chunk_repo(repo)}
    assert ids == {
        "lib/core.py::<module>",
        "lib/core.py::a",
        "tool.py::<module>",
        "tool.py::T",
        "tool.py::T.run",
    }


def test_chunk_repo_skips_binary_files(repo):
    chunks = chunk_repo(repo, include_unknown=True)
    paths = {c.path for c in chunks}
    assert "README.md" in paths  # unknown language -> line windows
    assert "logo.bin" not in paths  # not UTF-8 -> skipped, no crash


def test_repeated_names_get_unique_ids():
    source = (
        "from typing import overload\n\n\n"
        "@overload\ndef get(x: int) -> int: ...\n\n\n"
        "@overload\ndef get(x: str) -> str: ...\n\n\n"
        "def get(x):\n    return x\n"
    )
    ids = [c.id for c in chunk_file("m.py", source) if c.kind == "function"]
    assert ids == ["m.py::get", "m.py::get#2", "m.py::get#3"]
