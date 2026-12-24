"""check_task applies the proof rule. The sandbox runs are faked: each fake says pass or fail per
(test file or "suite", with or without the reference patch)."""

from pathlib import Path

import pytest

from evals import check_tasks

META = {
    "id": "task_99",
    "base": "demo-main",
    "visible_tests": "visible/test_task_99.py",
    "hidden_tests": "hidden/test_task_99_hidden.py",
    "reference_patch": "reference.diff",
}

# The outcome of a good task: tests fail before the fix, everything passes after.
GOOD = {
    ("visible", False): False,
    ("hidden", False): False,
    ("visible", True): True,
    ("hidden", True): True,
    ("suite", True): True,
}


@pytest.fixture
def task_dir(tmp_path: Path) -> Path:
    (tmp_path / "reference.diff").write_text("FIX", encoding="utf-8")
    return tmp_path


def fake_sandbox(monkeypatch, outcomes: dict, calls: list):
    """Replace both sandbox runners; `outcomes[(which, with_fix)]` = passed."""

    def which_of(test_file: str) -> str:
        return "hidden" if "hidden" in test_file else "visible"

    def fake_task_tests(repo, task_dir, base, patches, test_file):
        assert base == "demo-main"
        key = (which_of(test_file), patches == ("FIX",))
        calls.append(key)
        return outcomes[key], "1 passed" if outcomes[key] else "1 failed"

    def fake_tests(repo, base, patches, tests, extra_files=()):
        assert tests == check_tasks.SUITE
        key = ("suite", patches == ("FIX",))
        calls.append(key)
        return outcomes[key], "373 passed" if outcomes[key] else "2 failed, 371 passed"

    monkeypatch.setattr(check_tasks, "run_task_tests", fake_task_tests)
    monkeypatch.setattr(check_tasks, "run_tests", fake_tests)


def test_good_task_is_ok(monkeypatch, task_dir):
    calls: list = []
    fake_sandbox(monkeypatch, GOOD, calls)

    result = check_tasks.check_task(Path("repo"), task_dir, META)

    assert result.task_id == "task_99"
    assert result.ok is True
    assert result.problems == []
    assert sorted(calls) == sorted(GOOD)  # each of the five runs happened, once


@pytest.mark.parametrize(
    ("broken", "word"),
    [
        (("visible", False), "visible"),  # visible tests already pass on the base
        (("hidden", False), "hidden"),  # hidden tests already pass on the base
        (("visible", True), "visible"),  # reference fix doesn't make visible tests pass
        (("hidden", True), "hidden"),  # reference fix doesn't make hidden tests pass
        (("suite", True), "suite"),  # reference fix breaks the repo's own suite
    ],
)
def test_each_broken_rule_is_reported(monkeypatch, task_dir, broken, word):
    outcomes = dict(GOOD)
    outcomes[broken] = not outcomes[broken]
    fake_sandbox(monkeypatch, outcomes, [])

    result = check_tasks.check_task(Path("repo"), task_dir, META)

    assert result.ok is False
    assert len(result.problems) == 1
    assert word in result.problems[0].lower()


def test_problem_line_includes_pytest_tail(monkeypatch, task_dir):
    outcomes = dict(GOOD)
    outcomes[("suite", True)] = False
    fake_sandbox(monkeypatch, outcomes, [])

    result = check_tasks.check_task(Path("repo"), task_dir, META)

    assert "2 failed, 371 passed" in result.problems[0]


def test_all_problems_are_collected(monkeypatch, task_dir):
    outcomes = {key: not passed for key, passed in GOOD.items()}  # every rule broken
    fake_sandbox(monkeypatch, outcomes, [])

    result = check_tasks.check_task(Path("repo"), task_dir, META)

    assert result.ok is False
    assert len(result.problems) == 5


def test_skip_suite(monkeypatch, task_dir):
    calls: list = []
    fake_sandbox(monkeypatch, GOOD, calls)

    result = check_tasks.check_task(Path("repo"), task_dir, META, run_suite=False)

    assert result.ok is True
    assert ("suite", True) not in calls
