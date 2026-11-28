"""Smoke test: the Copier template renders for a project with no stack."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_template_renders_a_mise_toml_without_stack(tmp_path: Path) -> None:
    out = tmp_path / "demo"
    subprocess.run(
        [
            "copier", "copy", "--trust", "--defaults", "--quiet", "--vcs-ref", "HEAD",
            "--data", "project_name=demo",
            "--data", f"stacks={json.dumps([])}",
            "--data", 'ci=["github"]',
            "--data", "devkit_repo=https://github.com/Wihrt/devkit.git",
            "--data", "devkit_ref=HEAD",
            str(ROOT), str(out),
        ],
        check=True,
    )
    assert (out / "mise.toml").is_file()
