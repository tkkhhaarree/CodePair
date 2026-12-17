"""pr_05 proof: "omitted source characters" must count the WHOLE AGENTS.md, as documented."""

from pathlib import Path

from context_loader.collect import collect_project_context


def test_omitted_characters_cover_the_whole_large_file(tmp_path: Path):
    text = "# Rules\n\n" + "- keep every change small and tested\n" * 30_000  # ~1.1 MB
    (tmp_path / "AGENTS.md").write_text(text, encoding="utf-8")

    project = collect_project_context(tmp_path, include_nested_context=False)

    audit = project.instructions.selection
    assert audit is not None
    assert audit.chars_selected + audit.chars_omitted == len(text)
