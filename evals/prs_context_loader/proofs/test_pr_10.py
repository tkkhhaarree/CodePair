"""pr_10 proof: a malformed `packageManager` must not break the whole collection."""

import json
from pathlib import Path

import pytest
from context_loader.collect import collect_project_context


@pytest.mark.parametrize("manager", [None, 8, ["pnpm"]])
def test_malformed_package_manager_falls_back_to_npm(tmp_path: Path, manager):
    document = {"packageManager": manager, "scripts": {"build": "vite build"}}
    (tmp_path / "package.json").write_text(json.dumps(document), encoding="utf-8")

    project = collect_project_context(tmp_path, include_nested_context=False)

    assert "npm run build" in {command.invocation for command in project.commands}
