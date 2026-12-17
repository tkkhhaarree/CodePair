"""pr_06 proof: targets in a lowercase `makefile` must be listed as declared commands."""

from pathlib import Path

from context_loader.collect import collect_project_context


def test_lowercase_makefile_targets_are_declared(tmp_path: Path):
    (tmp_path / "makefile").write_text("build:\n\techo build\n", encoding="utf-8")

    project = collect_project_context(tmp_path, include_nested_context=False)

    assert [entry.name for entry in project.entry_files if entry.is_text] == ["makefile"]
    assert "make build" in {command.invocation for command in project.commands}
