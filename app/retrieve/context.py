"""Pick the related code to show the reviewer next to a diff (M3 step 6).

Plain code, no LLM: the reviewer only reads what this returns.

  diff -> files            source files only: test files in the PR (and files of languages we
                           don't know) add noise names, so they are skipped
       -> changed chunks   each changed line's OLD line number (the index holds the code before
                           the PR) -> the smallest chunk containing it (one SQL query)
       -> names            identifiers on the changed lines, minus keywords/built-ins, kept only
                           if the repo defines them and they aren't too common (`get`, `load`)
       -> queries          in priority order, each run its own way:
                             used_name     a name the change uses -> its DEFINITION (SQL lookup)
                             own_name      a changed function's name -> its USAGES (SQL lookup)
                             changed_code  the changed lines -> similar code (hybrid search)
       -> pick             within a size budget (lines), skipping the changed chunks themselves:
                           "slots" = each query's best first, then fill by RRF  (default)
                           "rrf"   = RRF over all queries only

Why lookups for names: we know the exact name, so a plain SQL filter returns the right chunk.
Search ranks by shared words/meaning, and put tests that repeat a name above its definition.
"""

import re
from dataclasses import dataclass, field
from typing import Literal

import psycopg

from app.diff import FileDiff, parse_diff
from app.languages import language_for
from app.retrieve.hybrid import rrf_merge
from app.retrieve.keyword import CHUNK_COLUMNS
from app.retrieve.search import search
from app.schemas import CodeChunk, SearchHit

IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
QueryKind = Literal["used_name", "own_name", "changed_code"]
Strategy = Literal["slots", "rrf"]

CANDIDATES_PER_QUERY = 10
MAX_QUERIES = 12  # bounds the work on big diffs
MAX_CODE_QUERY_CHARS = 1500  # a long hunk is cut; the start says enough about its meaning
BUDGET_LINES = 300  # total size of the related code put in the prompt
# A used name found in more chunks than this is too common to be worth a slot (`get`, `load`).
# Relative to repo size, with a floor so small repos aren't over-filtered.
COMMON_NAME_SHARE = 0.025
COMMON_NAME_MIN = 30
CODE_KINDS = ("function", "method", "class")  # skips outline chunks like <module>


@dataclass
class Query:
    kind: QueryKind
    text: str


@dataclass
class Context:
    chunks: list[CodeChunk]  # what goes into the prompt, best first
    changed: list[CodeChunk] = field(default_factory=list)  # the chunks the diff edits
    queries: list[Query] = field(default_factory=list)


def identifiers(lines: list[str], reserved: frozenset[str]) -> list[str]:
    """Names on these lines, first appearance first, each once, without reserved words."""
    matches_list = []
    for line in lines:
        matches = IDENTIFIER.findall(line)
        for match in matches:
            if match not in reserved and match not in matches_list:
                matches_list.append(match)

    return matches_list


def is_test_path(path: str) -> bool:
    spec = language_for(path)
    return spec is not None and spec.is_test_file(path)


def source_files(files: list[FileDiff]) -> list[FileDiff]:
    """Files worth building queries from: a language we know, and not a test file."""
    return [f for f in files if language_for(f.path) is not None and not is_test_path(f.path)]


def changed_line_numbers(file: FileDiff) -> list[int]:
    """OLD-file line numbers the diff touches. A removed line has its own; an added line has
    none, so it is placed at the old line just before it (or the first old line of its hunk)."""
    numbers = []
    for hunk in file.hunks:
        first_old = next((ln.old_no for ln in hunk.lines if ln.old_no is not None), None)
        last_old = None
        for ln in hunk.lines:
            if ln.old_no is not None:
                last_old = ln.old_no
            if ln.kind == "remove":
                numbers.append(ln.old_no)
            elif ln.kind == "add":
                anchor = last_old if last_old is not None else first_old
                if anchor is not None:
                    numbers.append(anchor)
    return sorted(set(numbers))


def changed_chunks(conn: psycopg.Connection, repo: str, files: list[FileDiff]) -> list[CodeChunk]:
    """The smallest chunk around each changed line: the edited function/method, not its class."""
    sql = f"""SELECT {CHUNK_COLUMNS} FROM chunks
        WHERE repo = %(repo)s AND path = %(path)s AND start_line <= %(line)s AND end_line >= %(line)s
        ORDER BY end_line - start_line LIMIT 1"""
    found: dict[str, CodeChunk] = {}
    for file in files:
        if file.is_new:  # nothing of it is in the index yet
            continue
        for line in changed_line_numbers(file):
            row = conn.execute(sql, {"repo": repo, "path": file.path, "line": line}).fetchone()
            if row:
                found.setdefault(row["id"], CodeChunk(**row))
    return list(found.values())


def short_name(qualname: str) -> str:
    """'Schema.from_dict' -> 'from_dict'; 'get_class#2' -> 'get_class'."""
    return qualname.split("#")[0].split(".")[-1]


def defined_names(conn: psycopg.Connection, repo: str) -> set[str]:
    """Every function/class/method name the repo defines."""
    rows = conn.execute(
        "SELECT DISTINCT qualname FROM chunks WHERE repo = %s AND kind = ANY(%s)",
        (repo, list(CODE_KINDS)),
    ).fetchall()
    return {short_name(row["qualname"]) for row in rows}


def _word(name: str) -> str:
    """Postgres regex for the whole word: \\m = word start, \\M = word end.
    Names are identifiers ([A-Za-z0-9_]), so they hold no regex special characters."""
    return rf"\m{name}\M"


def chunk_count(conn: psycopg.Connection, repo: str, name: str) -> int:
    """How many chunks mention this name as a whole word."""
    row = conn.execute(
        "SELECT count(*) AS n FROM chunks WHERE repo = %s AND text ~ %s", (repo, _word(name))
    ).fetchone()
    return row["n"]


def common_limit(conn: psycopg.Connection, repo: str) -> int:
    total = conn.execute("SELECT count(*) AS n FROM chunks WHERE repo = %s", (repo,)).fetchone()
    return max(COMMON_NAME_MIN, int(total["n"] * COMMON_NAME_SHARE))


def definitions(conn: psycopg.Connection, repo: str, name: str) -> list[SearchHit]:
    """Chunks that DEFINE this name: `name`, `Class.name`, or a repeat like `name#2`."""
    rows = conn.execute(
        f"""SELECT {CHUNK_COLUMNS} FROM chunks
        WHERE repo = %(repo)s AND kind = ANY(%(kinds)s)
          AND (qualname = %(name)s OR qualname LIKE %(method)s OR qualname LIKE %(repeat)s)
        ORDER BY end_line - start_line LIMIT %(k)s""",
        {
            "repo": repo,
            "kinds": list(CODE_KINDS),
            "name": name,
            "method": f"%.{name}",
            "repeat": f"{name}#%",
            "k": CANDIDATES_PER_QUERY,
        },
    ).fetchall()
    return [SearchHit(chunk=CodeChunk(**row), score=1.0) for row in rows]


def usages(conn: psycopg.Connection, repo: str, name: str) -> list[SearchHit]:
    """Functions/methods whose code contains this name as a whole word (callers, tests).
    Source before tests, then smaller first (a small caller fits the budget better)."""
    rows = conn.execute(
        f"""SELECT {CHUNK_COLUMNS} FROM chunks
        WHERE repo = %s AND kind IN ('function', 'method') AND text ~ %s""",
        (repo, _word(name)),
    ).fetchall()
    chunks = [CodeChunk(**row) for row in rows]
    chunks.sort(key=lambda c: (is_test_path(c.path), c.end_line - c.start_line))
    return [SearchHit(chunk=c, score=1.0) for c in chunks[:CANDIDATES_PER_QUERY]]


def build_queries(
    files: list[FileDiff], changed: list[CodeChunk], defined: set[str]
) -> list[Query]:
    """Queries in priority order (see the module docstring). Not yet cut to MAX_QUERIES."""
    own = [short_name(c.qualname) for c in changed if c.kind in CODE_KINDS]
    used: list[str] = []
    code: list[str] = []
    for file in files:
        spec = language_for(file.path)
        reserved = spec.reserved_words if spec else frozenset()
        for hunk in file.hunks:
            added = [ln.text for ln in hunk.lines if ln.kind == "add"]
            removed = [ln.text for ln in hunk.lines if ln.kind == "remove"]
            for name in identifiers(added, reserved) + identifiers(removed, reserved):
                if name in defined and name not in own and name not in used:
                    used.append(name)
            changed_text = "\n".join(line.strip() for line in added + removed if line.strip())
            if changed_text:
                code.append(changed_text[:MAX_CODE_QUERY_CHARS])
    queries = [Query("used_name", n) for n in used]
    queries += [Query("own_name", n) for n in dict.fromkeys(own)]  # dedupe, keep order
    queries += [Query("changed_code", t) for t in code]
    return queries


def run_query(conn: psycopg.Connection, repo: str, query: Query) -> list[SearchHit]:
    if query.kind == "used_name":
        return definitions(conn, repo, query.text)
    if query.kind == "own_name":
        return usages(conn, repo, query.text)
    return search(conn, repo, query.text, k=CANDIDATES_PER_QUERY, mode="hybrid")


def _size(chunk: CodeChunk) -> int:
    return len(chunk.text.splitlines())


def pick(
    result_lists: list[list[SearchHit]],
    exclude: set[str],
    budget: int = BUDGET_LINES,
    strategy: Strategy = "slots",
) -> list[CodeChunk]:
    """Choose chunks from the queries' results (lists in priority order) within the budget."""
    chosen: list[CodeChunk] = []
    taken = set(exclude)
    used = 0

    def try_add(chunk: CodeChunk) -> bool:
        nonlocal used  # lets this inner function change the outer variable
        if chunk.id in taken or used + _size(chunk) > budget:
            return False
        chosen.append(chunk)
        taken.add(chunk.id)
        used += _size(chunk)
        return True

    if strategy == "slots":
        for hits in result_lists:  # each query's best chunk that is new and fits
            for hit in hits:
                if try_add(hit.chunk):
                    break
    for hit in rrf_merge(result_lists):  # then fill the rest
        try_add(hit.chunk)
    return chosen


def build_context(
    conn: psycopg.Connection,
    repo: str,
    diff_text: str,
    strategy: Strategy = "slots",
    budget: int = BUDGET_LINES,
) -> Context:
    files = source_files(parse_diff(diff_text))
    changed = changed_chunks(conn, repo, files)
    queries = build_queries(files, changed, defined_names(conn, repo))
    limit = common_limit(conn, repo)
    queries = [
        q for q in queries if q.kind != "used_name" or chunk_count(conn, repo, q.text) <= limit
    ][:MAX_QUERIES]
    results = [run_query(conn, repo, q) for q in queries]
    chunks = pick(results, exclude={c.id for c in changed}, budget=budget, strategy=strategy)
    return Context(chunks=chunks, changed=changed, queries=queries)
