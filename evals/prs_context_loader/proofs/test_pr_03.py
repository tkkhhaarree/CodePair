"""pr_03 proof: the new instructions-first layout must be usable from the command line."""

from _repo import make_repo
from context_loader.cli import main


def test_cli_accepts_the_instructions_first_layout(tmp_path, capsys):
    repo = make_repo(tmp_path, {"AGENTS.md": "# Rules\n\nBe careful.\n"})

    exit_code = main(["--repo", str(repo), "--layout", "instructions-first"])
    output = capsys.readouterr().out

    assert exit_code == 0
    assert output.index("## Development Instructions") < output.index("## Git State")
