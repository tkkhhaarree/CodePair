"""Shared helpers for the task tests (visible and hidden). Copied next to the tests when they run.

Everything goes through `collect_project_context`, the package's entry point for collection, so a
fix may live anywhere in the code and still be measured the same way.
"""

from pathlib import Path

from context_loader.collect import collect_project_context


def project(tmp_path: Path, files: dict[str, str], **options):
    """Write `files` into a fresh folder and collect its project context."""
    repo = tmp_path / "repo"
    repo.mkdir()
    for name, text in files.items():
        (repo / name).write_text(text, encoding="utf-8")
    return collect_project_context(repo, include_nested_context=False, **options)


def commands(tmp_path: Path, files: dict[str, str]) -> list[str]:
    """Declared command invocations, in output order (parse errors left out)."""
    found = project(tmp_path, files).commands
    return [command.invocation for command in found if not command.parse_error]


def command_targets(tmp_path: Path, files: dict[str, str]) -> list[tuple[str, str | None]]:
    """(invocation, target) pairs, in output order (parse errors left out)."""
    found = project(tmp_path, files).commands
    return [(command.invocation, command.target) for command in found if not command.parse_error]


def selected_headings(instructions) -> list[str]:
    """Headings of the AGENTS.md sections chosen for output."""
    assert instructions.selection is not None, "AGENTS.md was not split into sections"
    return [entry.heading for entry in instructions.selection.selected_sections]


def all_headings(instructions) -> list[str]:
    """Every heading the selection knows about: chosen or only listed in the index."""
    assert instructions.selection is not None, "AGENTS.md was not split into sections"
    selection = instructions.selection
    return [
        entry.heading for entry in (*selection.selected_sections, *selection.indexed_only_sections)
    ]
