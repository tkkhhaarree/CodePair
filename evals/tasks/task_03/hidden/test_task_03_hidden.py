"""task_03 hidden tests: a BOM at the start of a justfile is ignored."""

from _helpers import commands

BOM = "\ufeff"


def test_first_recipe(tmp_path):
    justfile = f"{BOM}build:\n    cargo build\n\ntest:\n    cargo test\n"
    assert commands(tmp_path, {"justfile": justfile}) == ["just build", "just test"]


def test_first_line_private_attribute(tmp_path):
    justfile = f"{BOM}[private]\nsecret:\n    echo s\npublic:\n    echo p\n"
    assert commands(tmp_path, {"justfile": justfile}) == ["just public"]


def test_first_line_alias(tmp_path):
    justfile = f"{BOM}alias b := build\nbuild:\n    echo b\n"
    assert commands(tmp_path, {"justfile": justfile}) == ["just b", "just build"]


def test_first_line_variable_is_not_a_recipe(tmp_path):
    justfile = f'{BOM}version := "1.0"\nrelease:\n    echo {{{{version}}}}\n'
    assert commands(tmp_path, {"justfile": justfile}) == ["just release"]


def test_uppercase_justfile(tmp_path):
    justfile = f"{BOM}lint:\n    ruff check\n"
    assert commands(tmp_path, {"Justfile": justfile}) == ["just lint"]


def test_without_bom_unchanged(tmp_path):
    justfile = "build:\n    cargo build\ntest:\n    cargo test\n"
    assert commands(tmp_path, {"justfile": justfile}) == ["just build", "just test"]
