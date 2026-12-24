"""task_01 visible test: lines inside a Makefile `define` block are not targets."""

from _helpers import commands


def test_define_block_lines_are_not_targets(tmp_path):
    makefile = (
        "define HELP\nusage: make build\nnotes: see README\nendef\n\nbuild:\n\techo building\n"
    )

    assert commands(tmp_path, {"Makefile": makefile}) == ["make build"]
