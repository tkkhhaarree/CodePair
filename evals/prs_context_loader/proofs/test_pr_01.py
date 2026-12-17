"""pr_01 proof: a CLAUDE.md read as the instructions must be labelled as instructions."""

from _repo import make_repo
from context_loader.application import load_project_context


def test_claude_md_is_reported_as_the_instructions_source(tmp_path):
    repo = make_repo(tmp_path, {"CLAUDE.md": "# Rules\n\nRun the tests before committing.\n"})

    result = load_project_context(repo)

    kinds = {source.path.name: source.kind for source in result.sources}
    assert kinds.get("CLAUDE.md") == "agents"
