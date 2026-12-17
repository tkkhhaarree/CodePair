"""pr_07 proof: an absolute --path is relative to the repository root, not to --repo.

JSON formats accept any directory inside the worktree as --repo, so the two can differ.
"""

import os

from _repo import make_repo
from context_loader.cli import main


def test_absolute_path_selects_like_the_relative_one_from_a_subdirectory(tmp_path, capsysbinary):
    repo = make_repo(
        tmp_path,
        {
            "AGENTS.md": "# Rules\n\nkeep changes small\n",
            "docs/guide.md": "guide\n",
            "pkg/vendor_cloud/probe.py": "x = 1\n",
        },
    )
    target = "pkg/vendor_cloud/probe.py"
    base = ["--repo", os.fspath(repo / "docs"), "--format", "json", "--path"]

    relative_code = main([*base, target])
    relative_out = capsysbinary.readouterr().out
    absolute_code = main([*base, os.fspath(repo / target)])
    absolute_out = capsysbinary.readouterr().out

    assert relative_code == 0
    assert absolute_code == 0
    assert absolute_out == relative_out
