"""Tests for app/sandbox: the throwaway workspace and the locked-down container.

The first group needs nothing (git only, or a fake `subprocess.run`). The `docker` group runs
real containers and is skipped when Docker or the image is missing:
    docker build -t codepair-sandbox app/sandbox
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from app.sandbox import container
from app.sandbox.container import (
    CPUS,
    IMAGE,
    MAX_OUTPUT_CHARS,
    MEMORY,
    PIDS,
    docker_command,
    run_in_container,
)
from app.sandbox.workspace import WorkspaceError, workspace

# ---------------------------------------------------------------- docker_command (pure)


def option(args: list[str], flag: str) -> str | None:
    """The value of `flag` in either form: ["--flag", "v"] or ["--flag=v"]."""
    for i, arg in enumerate(args):
        if arg == flag and i + 1 < len(args):
            return args[i + 1]
        if arg.startswith(flag + "="):
            return arg.split("=", 1)[1]
    return None


@pytest.fixture
def args() -> list[str]:
    return docker_command(Path("/tmp/ws"), ["pytest", "-q", "tests/x.py"], "cp-test-1")


def test_command_starts_with_docker_run_and_removes_the_container(args):
    assert args[:2] == ["docker", "run"]
    assert "--rm" in args
    assert option(args, "--name") == "cp-test-1"


def test_command_has_every_limit(args):
    assert option(args, "--network") == "none"
    assert option(args, "--memory") == MEMORY
    assert option(args, "--memory-swap") == MEMORY
    assert option(args, "--cpus") == CPUS
    assert option(args, "--pids-limit") == str(PIDS)


def test_command_mounts_the_workdir_at_work(args):
    mount = option(args, "-v") or option(args, "--volume") or option(args, "--mount") or ""
    assert str(Path("/tmp/ws")) in mount and "/work" in mount
    assert (option(args, "-w") or option(args, "--workdir")) == "/work"


def test_command_ends_with_image_then_command_as_separate_args(args):
    assert args[-4:] == [IMAGE, "pytest", "-q", "tests/x.py"]


# ---------------------------------------------------------------- run_in_container (fake docker)


class FakeRun:
    """Stands in for subprocess.run: records every call; the first one can time out."""

    def __init__(self, stdout="", stderr="", returncode=0, timeout_output=None, times_out=False):
        self.calls: list[tuple[list[str], dict]] = []
        self.stdout, self.stderr, self.returncode = stdout, stderr, returncode
        self.times_out, self.timeout_output = times_out, timeout_output

    def __call__(self, args, **kwargs):
        self.calls.append((list(args), kwargs))
        if len(self.calls) == 1 and self.times_out:
            raise subprocess.TimeoutExpired(args, kwargs.get("timeout"), output=self.timeout_output)
        return subprocess.CompletedProcess(args, self.returncode, self.stdout, self.stderr)


@pytest.fixture
def fake(monkeypatch):
    def install(**kwargs) -> FakeRun:
        run = FakeRun(**kwargs)
        monkeypatch.setattr(container.subprocess, "run", run)
        return run

    return install


def test_run_returns_exit_code_and_output(fake):
    run = fake(stdout="3 passed", stderr="warn", returncode=0)
    result = run_in_container(Path("/tmp/ws"), ["pytest"], timeout=7)
    assert (result.exit_code, result.stdout, result.stderr) == (0, "3 passed", "warn")
    assert result.timed_out is False
    assert result.seconds >= 0
    args, kwargs = run.calls[0]
    assert args == docker_command(Path("/tmp/ws"), ["pytest"], option(args, "--name"))
    assert kwargs.get("timeout") == 7


def test_each_run_gets_its_own_container_name(fake):
    run = fake()
    run_in_container(Path("/tmp/ws"), ["true"])
    run_in_container(Path("/tmp/ws"), ["true"])
    names = [option(args, "--name") for args, _ in run.calls]
    assert names[0] and names[1] and names[0] != names[1]


def test_output_keeps_only_the_end(fake):
    fake(stdout="a" * 30_000 + "SUMMARY", stderr="b" * 25_000 + "END")
    result = run_in_container(Path("/tmp/ws"), ["pytest"])
    assert len(result.stdout) == MAX_OUTPUT_CHARS and result.stdout.endswith("SUMMARY")
    assert len(result.stderr) == MAX_OUTPUT_CHARS and result.stderr.endswith("END")


def test_timeout_kills_the_container_by_name(fake):
    run = fake(times_out=True, timeout_output=b"partial out")
    result = run_in_container(Path("/tmp/ws"), ["sleep", "999"], timeout=1)
    assert result.timed_out is True and result.exit_code is None
    assert result.stdout == "partial out"  # bytes on timeout, even with text=True
    name = option(run.calls[0][0], "--name")
    later = [args for args, _ in run.calls[1:]]
    assert any(name in args and ("kill" in args or "rm" in args) for args in later)


def test_timeout_with_no_output(fake):
    fake(times_out=True, timeout_output=None)
    result = run_in_container(Path("/tmp/ws"), ["sleep", "999"], timeout=1)
    assert (result.stdout, result.stderr, result.timed_out) == ("", "", True)


# ---------------------------------------------------------------- workspace (git only)


@pytest.fixture
def tiny_repo(tmp_path) -> Path:
    """A git repo with one LF file on branch `main`, committed with autocrlf on (like Windows)."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "core.autocrlf", "true")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (repo / "calc.py").write_bytes(b"def add(a, b):\n    return a - b\n")
    git("add", ".")
    git("commit", "-q", "-m", "init")
    return repo


FIX = """--- a/calc.py
+++ b/calc.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
"""


def test_workspace_copies_the_branch_with_lf_and_no_git_folder(tiny_repo):
    with workspace(tiny_repo, "main") as folder:
        assert (folder / "calc.py").read_bytes() == b"def add(a, b):\n    return a - b\n"
        assert not (folder / ".git").exists()
    assert not folder.exists()  # deleted afterwards


def test_workspace_applies_patches_even_with_crlf(tiny_repo):
    with workspace(tiny_repo, "main", (FIX.replace("\n", "\r\n"),)) as folder:
        assert b"return a + b" in (folder / "calc.py").read_bytes()


def test_workspace_bad_patch_or_ref_raises(tiny_repo):
    with pytest.raises(WorkspaceError), workspace(tiny_repo, "main", ("not a patch",)):
        pass
    with pytest.raises(WorkspaceError), workspace(tiny_repo, "no-such-branch"):
        pass


# ---------------------------------------------------------------- real containers


def _image_ready() -> bool:
    if shutil.which("docker") is None:
        return False
    probe = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, check=False)
    return probe.returncode == 0


docker = pytest.mark.skipif(
    not _image_ready(), reason="needs Docker and the codepair-sandbox image"
)


@docker
def test_real_run_sees_the_workdir_and_returns_exit_code(tiny_repo):
    with workspace(tiny_repo, "main", (FIX,)) as folder:
        code = "import calc, sys; print(calc.add(2, 3)); sys.exit(3)"
        result = run_in_container(folder, ["python", "-c", code], timeout=60)
    assert result.exit_code == 3 and result.stdout.strip() == "5"


@docker
def test_real_run_has_no_network(tmp_path):
    code = "import urllib.request; urllib.request.urlopen('http://1.1.1.1', timeout=3)"
    result = run_in_container(tmp_path, ["python", "-c", code], timeout=60)
    assert result.exit_code not in (0, None)


@docker
def test_real_timeout_kills_the_container(tmp_path):
    result = run_in_container(tmp_path, ["sleep", "60"], timeout=3)
    assert result.timed_out and result.seconds < 20
    running = subprocess.run(
        ["docker", "ps", "-q", "--filter", f"ancestor={IMAGE}"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert running.stdout.strip() == ""
