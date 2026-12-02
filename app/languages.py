"""Everything CodePair knows about each programming language, in one place.

The rest of the code never names a language. To support a new one, add an entry to LANGUAGES
(and install its tree-sitter grammar package). Later milestones add the linter and the test
command to the same entry.

Like an adapter in JS: one shape (LanguageSpec), one adapter per language.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath


@dataclass(frozen=True)  # frozen = read-only after creation
class LanguageSpec:
    name: str
    extensions: tuple[str, ...]  # e.g. (".py",)
    # Returns the tree-sitter grammar. A function, so the grammar package is only imported when
    # that language is actually used.
    load_grammar: Callable[[], object]
    # tree-sitter node types, which differ per grammar:
    function_types: frozenset[str]  # a function or method definition
    class_types: frozenset[str]  # a class definition
    wrapper_types: frozenset[str]  # a node wrapping a definition, e.g. Python's decorators
    # Words that are never worth searching the repo for: keywords and built-in names.
    reserved_words: frozenset[str] = frozenset()
    # Is this path a test file? (Test files in a PR add noise names to the related-code search.)
    is_test_file: Callable[[str], bool] = lambda path: False


def _python_reserved() -> frozenset[str]:
    import builtins
    import keyword

    return frozenset(keyword.kwlist + keyword.softkwlist + dir(builtins) + ["self", "cls"])


def _python_is_test_file(path: str) -> bool:
    """pytest's conventions: a tests/ or test/ folder, test_x.py or x_test.py."""
    p = PurePosixPath(path)
    return (
        "tests" in p.parts[:-1]
        or "test" in p.parts[:-1]
        or p.name.startswith("test_")
        or p.stem.endswith("_test")
        or p.name == "conftest.py"
    )


def _python_grammar() -> object:
    import tree_sitter_python

    return tree_sitter_python.language()


PYTHON = LanguageSpec(
    name="python",
    extensions=(".py",),
    load_grammar=_python_grammar,
    function_types=frozenset({"function_definition"}),
    class_types=frozenset({"class_definition"}),
    wrapper_types=frozenset({"decorated_definition"}),
    reserved_words=_python_reserved(),
    is_test_file=_python_is_test_file,
)

LANGUAGES: list[LanguageSpec] = [PYTHON]


def language_for(path: str) -> LanguageSpec | None:
    """The language of a file, by its extension, or None if we have no entry for it."""
    suffix = PurePosixPath(path).suffix.lower()
    for spec in LANGUAGES:
        if suffix in spec.extensions:
            return spec
    return None
