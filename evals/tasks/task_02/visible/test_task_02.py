"""task_02 visible test: grouped Makefile targets are listed."""

from _helpers import commands


def test_grouped_targets_are_listed(tmp_path):
    makefile = "parser.c parser.h &: grammar.y\n\tbison -d grammar.y\n\nbuild: parser.c\n"

    assert commands(tmp_path, {"Makefile": makefile}) == [
        "make build",
        "make parser.c",
        "make parser.h",
    ]
