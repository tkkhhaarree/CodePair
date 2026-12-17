"""pr_02 proof: an empty directory must still render as a directory, not as a file."""

from pathlib import Path

from context_loader.collect import collect_project_context
from context_loader.git import RepositoryState
from context_loader.render import render_markdown


def test_empty_directory_is_rendered_as_a_directory(tmp_path: Path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    project = collect_project_context(tmp_path, include_nested_context=False)
    state = RepositoryState(tmp_path, "main", "a" * 40, "not configured", "not available", (), ())

    tree = render_markdown(state, project).decode().split("## Directory Tree", 1)[1]
    lines = tree.splitlines()

    assert "src/" in lines
    assert any(line.startswith("logs/") for line in lines)
    assert "logs" not in lines  # a bare name means "file"
