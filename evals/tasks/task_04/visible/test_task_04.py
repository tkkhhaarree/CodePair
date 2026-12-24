"""task_04 visible test: Hatch default-environment scripts are declared commands."""

from _helpers import command_targets


def test_default_environment_script(tmp_path):
    pyproject = '[project]\nname = "demo"\n\n[tool.hatch.envs.default.scripts]\ntest = "pytest"\n'

    assert command_targets(tmp_path, {"pyproject.toml": pyproject}) == [
        ("hatch run test", "pytest")
    ]
