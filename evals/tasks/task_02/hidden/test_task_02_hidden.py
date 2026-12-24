"""task_02 hidden tests: grouped Makefile targets (`&:` and `&::`)."""

from _helpers import commands


def test_grouped_rule(tmp_path):
    makefile = "parser.c parser.h &: grammar.y\n\tbison -d grammar.y\n\nbuild: parser.c\n"
    assert commands(tmp_path, {"Makefile": makefile}) == [
        "make build",
        "make parser.c",
        "make parser.h",
    ]


def test_grouped_double_colon(tmp_path):
    makefile = "gen.c gen.h &:: spec.txt\n\tgen spec.txt\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make gen.c", "make gen.h"]


def test_no_space_before_ampersand(tmp_path):
    makefile = "out.a out.b&: in\n\tmake-both\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make out.a", "make out.b"]


def test_single_grouped_target(tmp_path):
    makefile = "docs &: README.md\n\tmkdocs build\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make docs"]


def test_grouped_target_specific_variable_is_ignored(tmp_path):
    makefile = "a b &: VAR = 1\nreal:\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make real"]


def test_normal_rules_unchanged(tmp_path):
    makefile = "all: build\nbuild test: dep\nclean::\nVAR := x\n"
    assert commands(tmp_path, {"Makefile": makefile}) == [
        "make all",
        "make build",
        "make clean",
        "make test",
    ]
