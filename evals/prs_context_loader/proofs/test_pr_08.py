"""pr_08 proof: a section naming the exact --path must carry the new `exact_path` reason."""

from pathlib import Path

from context_loader.collect import collect_project_context


def test_exact_path_reason_is_reported(tmp_path: Path):
    content = (
        "# Demo\n\n## Large Unrelated\n"
        + "unrelated filler line\n" * 1000
        + "\n## Handler Notes\nChange src/payments/handler.py only with a migration.\n"
    )
    (tmp_path / "AGENTS.md").write_text(content, encoding="utf-8")

    source = collect_project_context(
        tmp_path, path="src/payments/handler.py", include_nested_context=False
    ).instructions

    assert source.selection is not None
    entry = next(e for e in source.selection.selected_sections if e.heading == "Handler Notes")
    assert "exact_path" in entry.reasons
