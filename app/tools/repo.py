"""Repo tools for an agent: read files, find definitions/usages/tests, search code.

Two views of the code, and every result says which one it shows:
  - read_file reads the PR's version (a temp folder: base branch + the diff, see app/lint.py);
  - find_* / search_code / get_tests_for use the index, i.e. the code BEFORE the PR.

Every result is plain text for the LLM, capped in size (MAX_RESULT_LINES), so one call can't
flood the prompt. Bad input (unknown file, odd name) returns a short message instead of raising,
so the agent can correct itself. Tool arguments come from the LLM, which reads untrusted PR text,
so they are checked like user input: paths must stay inside the repo, names must be identifiers.
"""

import re
from pathlib import Path

import psycopg

from app.llm.tracing import traced
from app.retrieve.context import CODE_KINDS, _word, definitions, is_test_path, usages
from app.retrieve.keyword import CHUNK_COLUMNS
from app.retrieve.search import search
from app.schemas import CodeChunk

MAX_RESULT_LINES = 200  # cap on any one tool result
MAX_CHUNKS = 6  # cap on chunks per result
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def slice_lines(text: str, start: int, end: int | None) -> str:
    """Lines start..end of text (1-based, inclusive, clamped into the file, at most
    MAX_RESULT_LINES of them), each numbered "   12 | code"."""
    text_lines = text.split("\n")
    text_start = 1
    text_end = len(text_lines)

    start = max(start, text_start)
    end = text_end if end is None else min(text_end, end)
    end = min(end, start + MAX_RESULT_LINES - 1)

    block = ""

    for i in range(start, end + 1):
        block = block + f"{i:>5} | {text_lines[i - 1]}"
        if i < end:
            block = block + "\n"

    return block


def format_chunk(chunk: CodeChunk) -> str:
    """One indexed chunk as a block, numbered with its line numbers (code before the PR)."""
    lines = chunk.text.split("\n")
    body = "\n".join(f"{n:>5} | {line}" for n, line in enumerate(lines, start=chunk.start_line))
    return (
        f"--- {chunk.path} lines {chunk.start_line}-{chunk.end_line} ({chunk.qualname}) ---\n{body}"
    )


def format_chunks(chunks: list[CodeChunk], what: str) -> str:
    """Several chunks, within MAX_CHUNKS and MAX_RESULT_LINES, with a note if some were cut."""
    if not chunks:
        return f"No {what} found."
    blocks: list[str] = []
    used = 0
    for chunk in chunks[:MAX_CHUNKS]:
        size = chunk.text.count("\n") + 2  # +1 for the last line, +1 for the header
        if blocks and used + size > MAX_RESULT_LINES:
            break
        blocks.append(format_chunk(chunk))
        used += size
    left = len(chunks) - len(blocks)
    note = f"\n[{left} more not shown; narrow the query]" if left else ""
    return "\n\n".join(blocks) + note


class RepoTools:
    """The tools for one review: one repo index (conn, repo) and one PR tree on disk."""

    def __init__(self, conn: psycopg.Connection, repo: str, tree: Path):
        self.conn = conn
        self.repo = repo
        self.tree = tree.resolve()

    @traced("tool")
    def read_file(self, path: str, start: int = 1, end: int | None = None) -> str:
        """The PR's version of a file (or some of its lines), numbered."""
        target = (self.tree / path).resolve()
        # PR text could talk the agent into asking for "../../.env": refuse anything outside.
        if not target.is_relative_to(self.tree):
            return f"Refused: {path!r} is outside the repository."
        if not target.is_file():
            return f"No such file: {path!r}."
        text = target.read_text(encoding="utf-8", errors="replace")
        return f"--- {path} (PR version) ---\n{slice_lines(text, start, end)}"

    @traced("tool")
    def find_definition(self, name: str) -> str:
        """Where a function, method or class is defined (code before the PR)."""
        if not IDENTIFIER.fullmatch(name):
            return f"Not a valid name: {name!r}. Pass one identifier, e.g. 'set_value'."
        hits = definitions(self.conn, self.repo, name)
        return format_chunks([h.chunk for h in hits], f"definition of {name!r}")

    @traced("tool")
    def find_usages(self, name: str) -> str:
        """Functions/methods whose code mentions the name: callers, then tests."""
        if not IDENTIFIER.fullmatch(name):
            return f"Not a valid name: {name!r}. Pass one identifier, e.g. 'set_value'."
        hits = usages(self.conn, self.repo, name)
        return format_chunks([h.chunk for h in hits], f"usages of {name!r}")

    @traced("tool")
    def get_tests_for(self, name: str) -> str:
        """Test functions that mention the name (code before the PR)."""
        if not IDENTIFIER.fullmatch(name):
            return f"Not a valid name: {name!r}. Pass one identifier, e.g. 'set_value'."
        rows = self.conn.execute(
            f"""SELECT {CHUNK_COLUMNS} FROM chunks
            WHERE repo = %s AND kind = ANY(%s) AND text ~ %s
            ORDER BY end_line - start_line""",
            (self.repo, list(CODE_KINDS), _word(name)),
        ).fetchall()
        tests = [CodeChunk(**row) for row in rows if is_test_path(row["path"])]
        return format_chunks(tests, f"tests mentioning {name!r}")

    @traced("tool")
    def search_code(self, query: str) -> str:
        """Code similar in meaning to a description or snippet (hybrid search + reranker)."""
        if not query.strip():
            return "Empty query."
        hits = search(self.conn, self.repo, query, k=MAX_CHUNKS, mode="rerank")
        return format_chunks([h.chunk for h in hits], f"code matching {query!r}")
