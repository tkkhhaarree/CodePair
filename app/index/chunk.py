"""Split a repo into searchable chunks (M3 step 1).

    git ls-files -> each file -> language entry? -> tree-sitter chunks   (functions, methods,
                                                                          class + file outlines)
                                 no entry?       -> fixed blocks of lines (fallback)

One chunk per function and per method. A method chunk starts with its class line(s), so it keeps
its context. A class chunk and a module chunk are OUTLINES: everything except the bodies of the
definitions inside them, which are shown as "def name(...): ...". Nested functions stay inside
their parent function.

Definitions inside if/try blocks at the top level are not split out; they stay in the module chunk.

Run:  python -m app.index.chunk D:\\marshmallow            (counts and sizes)
      python -m app.index.chunk D:\\marshmallow register   (also print the chunks named register)
"""

import argparse
import subprocess
from collections import Counter
from functools import cache
from pathlib import Path

from tree_sitter import Language, Node, Parser

from app.languages import LanguageSpec, language_for
from app.schemas import CodeChunk

WINDOW_LINES = 60  # fallback chunk size for files with no language entry


def list_files(root: Path, include_unknown: bool = False) -> list[str]:
    """Files git tracks under root (repo-relative, forward slashes).

    git decides what belongs to the repo, so .venv, build folders and anything in .gitignore are
    skipped in any project layout. By default only files with a language entry are returned.
    """
    result = subprocess.run(
        ["git", "ls-files", "-z"],  # -z: separate names with NUL, so odd file names are safe
        cwd=root,
        capture_output=True,
        check=True,
    )
    paths = [p for p in result.stdout.decode("utf-8").split("\0") if p]
    if include_unknown:
        return paths
    return [p for p in paths if language_for(p) is not None]


def chunk_repo(root: Path, include_unknown: bool = False) -> list[CodeChunk]:
    """All chunks of all files in the repo at root.

    TODO (you): for each file from list_files, read its text (skip non-UTF-8 files), chunk it
    with chunk_file, and return one flat list of all chunks.
    """

    paths = list_files(root=root, include_unknown=include_unknown)
    chunks = []
    for p in paths:
        try:
            text = Path(rf"{root}/{p}").read_text(encoding="utf-8")
            chunk = chunk_file(path=p, source=text)
            chunks.extend(chunk)
        except UnicodeDecodeError:
            continue

    return chunks


def chunk_file(path: str, source: str) -> list[CodeChunk]:
    """Chunks of one file. Uses the language entry if there is one, else blocks of lines."""
    spec = language_for(path)
    if spec is None:
        return _window_chunks(path, source)
    return _TreeChunker(spec, path, source).run()


@cache  # build each language's parser once, then reuse it
def _parser(spec: LanguageSpec) -> Parser:
    return Parser(Language(spec.load_grammar()))


class _TreeChunker:
    """Walks one file's syntax tree and collects its chunks."""

    def __init__(self, spec: LanguageSpec, path: str, source: str):
        self.spec = spec
        self.path = path
        # tree-sitter works on bytes and reports byte offsets, so we slice the bytes.
        self.src = source.encode("utf-8")
        self.chunks: list[CodeChunk] = []
        self.seen: Counter[str] = Counter()  # how often each qualname appeared so far

    def run(self) -> list[CodeChunk]:
        root = _parser(self.spec).parse(self.src).root_node
        definitions = self._definitions(root)
        outline = self._outline(root, root.start_byte, definitions)
        if outline.strip():
            self._add("module", "<module>", root, outline)
        self._walk(definitions, class_lines=[], prefix="")
        return self.chunks

    def _walk(self, definitions: list[tuple[Node, Node]], class_lines: list[str], prefix: str):
        """Make chunks for these definitions; go into classes, not into functions."""
        for outer, node in definitions:
            name = self._text(node.child_by_field_name("name"))
            qualname = prefix + name
            if node.type in self.spec.class_types:
                inner = self._definitions(node.child_by_field_name("body"))
                outline = self._outline(outer, self._line_start(outer), inner)
                self._add("class", qualname, outer, outline)
                header = self._signature(node)  # "class String(Field):" (without decorators)
                self._walk(inner, class_lines + [header], prefix=qualname + ".")
            else:
                text = self._text(outer, from_byte=self._line_start(outer))
                if class_lines:
                    self._add("method", qualname, outer, "\n".join(class_lines + [text]))
                else:
                    self._add("function", qualname, outer, text)

    def _definitions(self, container: Node | None) -> list[tuple[Node, Node]]:
        """Direct children that are functions or classes, as (outer node, definition node).

        outer = the node including decorators, definition = the def/class itself.
        """
        if container is None:
            return []
        found = []
        for child in container.children:
            node = child
            if child.type in self.spec.wrapper_types:
                node = child.child_by_field_name("definition")
            if node is not None and node.type in self.spec.function_types | self.spec.class_types:
                found.append((child, node))
        return found

    def _outline(self, container: Node, start: int, definitions: list[tuple[Node, Node]]) -> str:
        """The container's text with each definition's body replaced by '...'."""
        parts, cursor = [], start
        for outer, node in definitions:
            parts.append(self._bytes(cursor, outer.start_byte))
            body = node.child_by_field_name("body")
            parts.append(self._bytes(outer.start_byte, body.start_byte).rstrip() + " ...")
            cursor = outer.end_byte
        parts.append(self._bytes(cursor, container.end_byte))
        return "".join(parts)

    def _signature(self, node: Node) -> str:
        """Definition line(s) up to the body, with the original indentation."""
        body = node.child_by_field_name("body")
        return self._bytes(self._line_start(node), body.start_byte).rstrip()

    def _line_start(self, node: Node) -> int:
        """Byte offset of the start of the node's first line (so indentation is kept)."""
        return node.start_byte - node.start_point.column

    def _text(self, node: Node, from_byte: int | None = None) -> str:
        start = node.start_byte if from_byte is None else from_byte
        return self._bytes(start, node.end_byte)

    def _bytes(self, start: int, end: int) -> str:
        return self.src[start:end].decode("utf-8", errors="replace")

    def _add(self, kind: str, qualname: str, node: Node, text: str) -> None:
        # The same name can be defined twice in one file (typing.overload, property setters).
        # Number the repeats so every id stays unique: get_class, get_class#2, get_class#3.
        self.seen[qualname] += 1
        if self.seen[qualname] > 1:
            qualname = f"{qualname}#{self.seen[qualname]}"
        self.chunks.append(
            CodeChunk(
                id=f"{self.path}::{qualname}",
                path=self.path,
                language=self.spec.name,
                kind=kind,
                qualname=qualname,
                start_line=node.start_point.row + 1,  # tree-sitter rows start at 0
                end_line=node.end_point.row + 1,
                text=text,
            )
        )


def _window_chunks(path: str, source: str) -> list[CodeChunk]:
    """Fallback: blocks of WINDOW_LINES lines, for languages with no entry."""
    lines = source.splitlines(keepends=True)
    chunks = []
    for start in range(0, len(lines), WINDOW_LINES):
        block = lines[start : start + WINDOW_LINES]
        first, last = start + 1, start + len(block)
        chunks.append(
            CodeChunk(
                id=f"{path}::lines {first}-{last}",
                path=path,
                language="text",
                kind="window",
                qualname=f"lines {first}-{last}",
                start_line=first,
                end_line=last,
                text="".join(block),
            )
        )
    return chunks


def _text_lines(chunk: CodeChunk) -> int:
    return chunk.text.count("\n") + 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Split a git repo into searchable chunks.")
    parser.add_argument("root", type=Path, help="the repo folder")
    parser.add_argument("show", nargs="?", help="print the chunks with this name, e.g. register")
    args = parser.parse_args()

    chunks = chunk_repo(args.root)
    files = {c.path for c in chunks}
    print(f"{len(chunks)} chunks from {len(files)} files")
    for kind, n in Counter(c.kind for c in chunks).most_common():
        sizes = sorted(_text_lines(c) for c in chunks if c.kind == kind)
        biggest = max((c for c in chunks if c.kind == kind), key=_text_lines)
        print(
            f"  {kind:<9}{n:>5}   lines: median {sizes[len(sizes) // 2]:>3}, "
            f"largest {sizes[-1]:>4} ({biggest.id})"
        )

    for c in chunks:
        if args.show and c.qualname.split("#")[0].split(".")[-1] == args.show:
            print(f"\n--- {c.id}  ({c.kind}, lines {c.start_line}-{c.end_line}) ---")
            print(c.text)


if __name__ == "__main__":
    main()
