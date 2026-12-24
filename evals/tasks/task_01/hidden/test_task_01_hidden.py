"""task_01 hidden tests: `define ... endef` blocks in a Makefile, with the usual variants."""

import pytest
from _helpers import commands


def test_basic_block(tmp_path):
    makefile = (
        "define HELP\nusage: make build\nnotes: see README\nendef\n\nbuild:\n\techo building\n"
    )
    assert commands(tmp_path, {"Makefile": makefile}) == ["make build"]


@pytest.mark.parametrize(
    "opening", ["define BODY =", "define BODY :=", "define BODY ::=", "define BODY"]
)
def test_assignment_forms(tmp_path, opening):
    makefile = f"{opening}\nfake: target\nendef\nreal:\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make real"]


@pytest.mark.parametrize("prefix", ["override ", "export ", "override export "])
def test_prefixed_define(tmp_path, prefix):
    makefile = f"{prefix}define BODY\nfake: target\nendef\nreal:\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make real"]


def test_nested_define_needs_both_endefs(tmp_path):
    makefile = "define OUTER\ndefine INNER\ninner: x\nendef\nstill-outer: y\nendef\nafter:\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make after"]


def test_endef_with_comment(tmp_path):
    makefile = "define BODY\nfake: target\nendef # end of BODY\nreal:\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make real"]


def test_targets_before_and_after_block(tmp_path):
    makefile = "all: build\n\ndefine NOTE\ntodo: later\nendef\n\nbuild:\n\techo\ntest: build\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make all", "make build", "make test"]


def test_target_named_like_the_directive_is_still_listed(tmp_path):
    makefile = "define-docs:\n\techo docs\ndefined: x\n"
    assert commands(tmp_path, {"Makefile": makefile}) == ["make define-docs", "make defined"]
