"""task_03 visible test: a justfile with a BOM keeps its first recipe."""

from _helpers import commands


def test_first_recipe_after_bom_is_listed(tmp_path):
    justfile = "\ufeffbuild:\n    cargo build\n\ntest:\n    cargo test\n"

    assert commands(tmp_path, {"justfile": justfile}) == ["just build", "just test"]
