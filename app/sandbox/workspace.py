"""A throwaway copy of a repo at one branch, optionally with patches applied.

This is what gets mounted into the sandbox container: the container only ever sees this copy,
never the real repo. Nothing here runs the repo's code; we only call git.
"""

import io
import subprocess
import tarfile
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class WorkspaceError(Exception):
    """The copy could not be made or a patch did not apply."""


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    # core.autocrlf=false: on Windows git would otherwise hand out CRLF line endings, and
    # Linux tools in the container (and patches made from LF files) expect LF.
    result = subprocess.run(
        ["git", "-c", "core.autocrlf=false", *args],
        cwd=repo,
        input=stdin,
        capture_output=True,
        check=False,  # we check the return code ourselves, to raise our own error
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise WorkspaceError(f"git {args[0]} failed: {message}")
    return result.stdout


def export_tree(repo: Path, ref: str, dest: Path) -> None:
    """Write the files of `ref` (a branch, tag or commit) into `dest`, without the .git folder."""
    archive = _git(repo, "archive", "--format=tar", ref)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter="data")  # "data" refuses absolute paths and ../ escapes


def apply_patch(dest: Path, patch: str) -> None:
    """Apply a unified diff to the files in `dest` (a plain folder, not a git repo)."""
    # Patches written on Windows can carry CRLF; the demo repo's files are LF.
    data = patch.replace("\r\n", "\n").encode("utf-8")
    _git(dest, "apply", "--whitespace=nowarn", "-", stdin=data)


@contextmanager
def workspace(repo: Path, ref: str, patches: tuple[str, ...] = ()) -> Iterator[Path]:
    """Yield a temp folder holding `ref`'s files with `patches` applied; delete it afterwards.

    with workspace(Path("D:/context-loader"), "pr-01-branch", (fix_diff,)) as folder:
        run_in_container(folder, ["pytest", "-q", "proof_test.py"])
    """
    with tempfile.TemporaryDirectory(prefix="codepair-ws-") as tmp:
        dest = Path(tmp)
        export_tree(repo, ref, dest)
        for patch in patches:
            apply_patch(dest, patch)
        yield dest
