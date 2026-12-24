"""task_05 hidden tests: setext headings in AGENTS.md section selection."""

from _helpers import all_headings, project, selected_headings

FILLER = "build lint package release command only\n" * 140


def _blocks(style: str) -> str:
    """Nine long filler sections, so the file is too big to include whole and selection kicks in."""
    if style == "setext":
        return "".join(
            f"Command Block {index}\n-------------\n{FILLER}\n" for index in range(1, 10)
        )
    return "".join(f"## Command Block {index}\n{FILLER}\n" for index in range(1, 10))


def _collect(tmp_path, agents: str, **options):
    return project(tmp_path, {"AGENTS.md": agents}, **options).instructions


def test_level_two_section_selected_by_focus(tmp_path):
    agents = (
        "Project Rules\n=============\n\nCore rule.\n\n"
        + _blocks("setext")
        + "Vendor Cloud Notes\n------------------\nVENDOR_GATE: probe the runtime first.\n"
    )
    instructions = _collect(tmp_path, agents, focus="vendor cloud")
    assert "Vendor Cloud Notes" in selected_headings(instructions)
    assert "VENDOR_GATE" in instructions.content
    assert "Command Block 5" not in selected_headings(instructions)


def test_levels_from_underline_character(tmp_path):
    agents = (
        "Project Rules\n=============\n\nCore rule.\n\n"
        + _blocks("setext")
        + "Vendor Cloud Notes\n------------------\nVENDOR_GATE\n"
    )
    selection = _collect(tmp_path, agents, focus="vendor cloud").selection
    entries = {entry.heading: entry.heading_level for entry in selection.selected_sections}
    entries.update(
        {entry.heading: entry.heading_level for entry in selection.indexed_only_sections}
    )
    assert entries["Project Rules"] == 1
    assert entries["Vendor Cloud Notes"] == 2


def test_underline_may_be_indented_and_have_trailing_spaces(tmp_path):
    agents = (
        "# Project\n\nintro\n\n"
        + _blocks("atx")
        + "   Vendor Cloud Notes   \n   ---   \nVENDOR_GATE\n"
    )
    instructions = _collect(tmp_path, agents, focus="vendor cloud")
    assert "Vendor Cloud Notes" in selected_headings(instructions)


def test_mixed_styles(tmp_path):
    agents = (
        "# Project\n\nintro\n\n"
        + _blocks("atx")
        + "Vendor Cloud Notes\n==\nVENDOR_GATE\n\n## Release Steps\nrelease notes\n"
    )
    instructions = _collect(tmp_path, agents, focus="vendor cloud")
    headings = all_headings(instructions)
    assert "Vendor Cloud Notes" in selected_headings(instructions)
    assert "Release Steps" in headings
    assert "Command Block 3" in headings


def test_separator_after_blank_line_is_not_a_heading(tmp_path):
    agents = (
        "# Project\n\nintro\n\n---\n\n" + _blocks("atx") + "## Vendor Cloud Notes\nVENDOR_GATE\n"
    )
    headings = all_headings(_collect(tmp_path, agents, focus="vendor cloud"))
    assert "" not in headings
    assert "intro" not in headings
    assert "---" not in headings


def test_atx_heading_line_is_not_underlined_into_another(tmp_path):
    agents = "# Project\n\nintro\n\n" + _blocks("atx") + "## Vendor Cloud Notes\n---\nVENDOR_GATE\n"
    headings = all_headings(_collect(tmp_path, agents, focus="vendor cloud"))
    assert "## Vendor Cloud Notes" not in headings
    assert headings.count("Vendor Cloud Notes") == 1


def test_indented_code_line_is_not_a_heading(tmp_path):
    agents = (
        "# Project\n\nintro\n\n"
        + _blocks("atx")
        + "## Vendor Cloud Notes\nVENDOR_GATE\n\n    code line\n    ---\n"
    )
    headings = all_headings(_collect(tmp_path, agents, focus="vendor cloud"))
    assert "code line" not in headings


def test_lines_inside_fences_are_not_headings(tmp_path):
    agents = (
        "# Project\n\nintro\n\n"
        + _blocks("atx")
        + "## Vendor Cloud Notes\nVENDOR_GATE\n\n```text\nFenced Title\n------------\n```\n"
    )
    headings = all_headings(_collect(tmp_path, agents, focus="vendor cloud"))
    assert "Fenced Title" not in headings


def test_atx_only_file_unchanged(tmp_path):
    agents = "# Project\n\nintro\n\n" + _blocks("atx") + "## Vendor Cloud Notes\nVENDOR_GATE\n"
    instructions = _collect(tmp_path, agents, focus="vendor cloud")
    assert "Vendor Cloud Notes" in selected_headings(instructions)
    assert "Command Block 1" in all_headings(instructions)
