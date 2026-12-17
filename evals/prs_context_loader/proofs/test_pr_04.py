"""pr_04 proof: a staged rename must not break collecting the Git state."""

from _repo import git, make_repo
from context_loader.git import collect_repository


def test_staged_rename_is_collected(tmp_path):
    repo = make_repo(tmp_path, {"old_name.txt": "hello\n", "keep.txt": "keep\n"})
    git(repo, "mv", "old_name.txt", "new_name.txt")

    _location, state = collect_repository(repo)

    paths = [change.path for change in state.changes]
    assert "new_name.txt" in paths
    assert "old_name.txt" not in paths  # the source path is not a change of its own
