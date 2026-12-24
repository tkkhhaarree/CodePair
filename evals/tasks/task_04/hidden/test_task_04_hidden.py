"""task_04 hidden tests: Hatch environment scripts as declared commands."""

from _helpers import command_targets, project


def _pyproject(body: str) -> dict[str, str]:
    return {"pyproject.toml": '[project]\nname = "demo"\n\n' + body}


def test_default_environment(tmp_path):
    files = _pyproject('[tool.hatch.envs.default.scripts]\ntest = "pytest"\n')
    assert command_targets(tmp_path, files) == [("hatch run test", "pytest")]


def test_named_environment(tmp_path):
    files = _pyproject('[tool.hatch.envs.docs.scripts]\nbuild = "mkdocs build"\n')
    assert command_targets(tmp_path, files) == [("hatch run docs:build", "mkdocs build")]


def test_list_of_commands_is_joined(tmp_path):
    files = _pyproject(
        '[tool.hatch.envs.default.scripts]\ncov = ["coverage run -m pytest", "coverage report"]\n'
    )
    assert command_targets(tmp_path, files) == [
        ("hatch run cov", "coverage run -m pytest && coverage report")
    ]


def test_invalid_values_are_skipped(tmp_path):
    files = _pyproject(
        "[tool.hatch.envs.default.scripts]\n"
        "empty = []\n"
        'mixed = ["ok", 3]\n'
        "number = 5\n"
        'table = { cmd = "x" }\n'
        'good = "pytest"\n'
    )
    assert command_targets(tmp_path, files) == [("hatch run good", "pytest")]


def test_order_default_first_then_alphabetical(tmp_path):
    files = _pyproject(
        "[project.scripts]\n"
        'demo = "demo.cli:main"\n\n'
        "[tool.hatch.envs.lint.scripts]\n"
        'style = "ruff check"\n'
        'fmt = "ruff format"\n\n'
        "[tool.hatch.envs.default.scripts]\n"
        'test = "pytest"\n'
        'cov = "coverage run"\n\n'
        "[tool.hatch.envs.docs.scripts]\n"
        'serve = "mkdocs serve"\n'
    )
    assert [invocation for invocation, _ in command_targets(tmp_path, files)] == [
        "demo",
        "hatch run cov",
        "hatch run test",
        "hatch run docs:serve",
        "hatch run lint:fmt",
        "hatch run lint:style",
    ]


def test_without_project_table(tmp_path):
    files = {"pyproject.toml": '[tool.hatch.envs.default.scripts]\ntest = "pytest"\n'}
    assert command_targets(tmp_path, files) == [("hatch run test", "pytest")]


def test_environment_without_scripts(tmp_path):
    files = _pyproject('[tool.hatch.envs.default]\ndependencies = ["pytest"]\n')
    assert command_targets(tmp_path, files) == []


def test_invalid_toml_still_reports_parse_error(tmp_path):
    found = project(tmp_path, {"pyproject.toml": "[tool.hatch.envs.default.scripts\n"}).commands
    assert [(command.source, command.parse_error) for command in found] == [
        ("pyproject.toml", True)
    ]
