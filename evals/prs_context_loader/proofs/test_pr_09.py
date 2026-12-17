"""pr_09 proof: focus-selected sections must survive when only the last one does not fit.

The size below was found by search: it puts the full selection a few bytes over the 16 KiB
AGENTS budget, inside the gap the new audit line opens in the budget estimate.
"""

from pathlib import Path

from context_loader.agents import render_agents_selection_audit
from context_loader.collect import collect_project_context
from context_loader.model import AGENTS_LIMIT_BYTES


def _agents(pad: int) -> str:
    parts = ["# Demo\nintro\n\n"]
    for index in range(10):
        parts.append(f"## Vendor Part {index}\n" + "vendor rule line text\n" * 70 + "\n")
    parts.append("## Vendor Last\nLAST_TARGET\n" + "x" * pad + "\n")
    return "".join(parts)


def test_selection_keeps_matching_sections_near_the_budget(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_text(_agents(31), encoding="utf-8")

    source = collect_project_context(
        tmp_path, focus="vendor", include_nested_context=False
    ).instructions

    assert source.selection is not None
    selected = [entry.heading for entry in source.selection.selected_sections]
    assert "Vendor Part 9" in selected
    size = len(source.content.encode()) + len(
        render_agents_selection_audit(source.selection).encode()
    )
    assert size <= AGENTS_LIMIT_BYTES
