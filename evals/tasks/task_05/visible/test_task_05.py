"""task_05 visible test: a setext section in a long AGENTS.md can be selected by --focus."""

from _helpers import project, selected_headings

FILLER = "build lint package release command only\n" * 140


def test_setext_section_is_selected_by_focus(tmp_path):
    agents = (
        "Project Rules\n=============\n\nCore rule.\n\n"
        + "".join(f"Command Block {index}\n-------------\n{FILLER}\n" for index in range(1, 10))
        + "Vendor Cloud Notes\n------------------\nVENDOR_GATE: probe the runtime first.\n"
    )

    instructions = project(tmp_path, {"AGENTS.md": agents}, focus="vendor cloud").instructions

    assert "Vendor Cloud Notes" in selected_headings(instructions)
    assert "VENDOR_GATE" in instructions.content
