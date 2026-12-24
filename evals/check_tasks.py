"""Proof rule for the developer task set: each task must be real, solvable, and safe to solve.

For each evals/tasks/task_NN, in the sandbox (app/sandbox):
  1. visible tests and hidden tests FAIL on the task's base branch (the task isn't already done);
  2. both PASS on the base + the reference patch (the task can be solved);
  3. the repo's own suite PASSES on the base + the reference patch (solving it breaks nothing).

    python -m evals.check_tasks --repo-path D:\\context-loader
    python -m evals.check_tasks --repo-path D:\\context-loader --tasks task_01 task_02
    python -m evals.check_tasks --repo-path D:\\context-loader --skip-suite   (fast: steps 1-2 only)
"""

import argparse
import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from app.sandbox.container import run_in_container
from app.sandbox.workspace import workspace

TASKS_DIR = Path("evals/tasks")
HELPERS = TASKS_DIR / "_helpers.py"  # shared by the task tests, copied next to them
SUITE = ["tests", "--ignore=tests/test_installed_package.py"]  # needs a pip install: no network
SUITE_TIMEOUT = 900.0


def run_tests(
    repo: Path,
    base: str,
    patches: tuple[str, ...],
    tests: list[str],
    extra_files: tuple[Path, ...] = (),
) -> tuple[bool, str]:
    """(passed, last line of pytest output) for `tests` on `base` + `patches`, in the sandbox.

    `extra_files` (test files and their helpers) are copied into the workspace root first, and
    `tests` may name them or folders of the repo itself.
    """
    with workspace(repo, base, patches) as folder:
        for path in extra_files:
            shutil.copy(path, folder / path.name)
        result = run_in_container(
            folder,
            ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests],
            timeout=SUITE_TIMEOUT,
        )
    lines = result.stdout.strip().splitlines()
    tail = lines[-1] if lines else result.stderr.strip()[-300:]
    if result.timed_out:
        tail = f"timed out after {result.seconds:.0f}s"
    return result.exit_code == 0, tail


def run_task_tests(
    repo: Path, task_dir: Path, base: str, patches: tuple[str, ...], test_file: str
) -> tuple[bool, str]:
    """Run one of the task's own test files (visible or hidden) on `base` + `patches`."""
    test = task_dir / test_file
    return run_tests(repo, base, patches, [test.name], (HELPERS, test))


@dataclass
class TaskCheck:
    task_id: str
    ok: bool
    problems: list[str] = field(default_factory=list)  # one line per broken rule, empty when ok


def check_task(repo: Path, task_dir: Path, meta: dict, *, run_suite: bool = True) -> TaskCheck:
    """Apply the proof rule (module docstring) to one task and say which rules it breaks.

    `meta` is the task.json: `base` (branch), `visible_tests`, `hidden_tests`, `reference_patch`
    (paths relative to `task_dir`). With `run_suite=False`, skip rule 3.
    """
    base = meta["base"]
    # The base alone is (), and the base + the reference fix is a 1-item tuple.
    fix = ((task_dir / meta["reference_patch"]).read_text(encoding="utf-8"),)
    problems: list[str] = []

    for label, key in [("visible", "visible_tests"), ("hidden", "hidden_tests")]:
        # Rule 1: on the base, the tests must FAIL (otherwise they don't catch anything).
        passed, tail = run_task_tests(repo, task_dir, base, (), meta[key])
        if passed:
            problems.append(f"{label} tests pass on the base, so they don't catch the bug ({tail})")
        # Rule 2: with the fix, the tests must PASS (otherwise the task can't be solved).
        passed, tail = run_task_tests(repo, task_dir, base, fix, meta[key])
        if not passed:
            problems.append(f"{label} tests fail with the reference patch ({tail})")

    # Rule 3: the repo's own suite must still pass with the fix (solving it breaks nothing).
    if run_suite:
        passed, tail = run_tests(repo, base, fix, SUITE)
        if not passed:
            problems.append(f"suite fails with the reference patch ({tail})")

    return TaskCheck(meta["id"], ok=not problems, problems=problems)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--repo-path", required=True, type=Path, help="local clone of the demo repo"
    )
    parser.add_argument("--tasks", nargs="*", help="only these task ids")
    parser.add_argument("--skip-suite", action="store_true", help="skip rule 3 (the slow part)")
    args = parser.parse_args()

    checked = ok_count = 0
    for task_dir in sorted(TASKS_DIR.glob("task_*")):
        meta = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
        if args.tasks and meta["id"] not in args.tasks:
            continue
        result = check_task(args.repo_path, task_dir, meta, run_suite=not args.skip_suite)
        checked += 1
        ok_count += result.ok
        print(f"{result.task_id}: {'OK' if result.ok else 'BROKEN'}")
        for problem in result.problems:
            print(f"  - {problem}")
    print(f"{ok_count}/{checked} tasks hold")


if __name__ == "__main__":
    main()
