"""Helpers shared by every acceptance test of DevKit.

Exposed as plain functions, imported by the tests:

    from conftest import render, run

- ``render(tmp_path, **answers) -> Path``: renders the template from the working
  tree with ``copier copy --trust --defaults``, makes the first commit and returns
  the project directory.
- ``run(project, *cmd, env=None, check=False) -> CompletedProcess``: runs a
  command inside the project with captured text output.
- ``commit_all(project, message)``: stages everything and commits, retrying once
  when a hook rewrote files.
- ``harness(*args) -> CompletedProcess``: runs the DevKit ``harness`` binary
  (a mise tool of this repository) from the repository root.
- ``junit_cases(report, case_id) -> list[tuple[str, bool]]``: the testcases of a
  JUnit file whose name carries a criterion ID, with their verdict.
"""

import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _answer(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _git_env() -> list[str]:
    out = subprocess.run(
        ["git", "rev-parse", "--local-env-vars"],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.split()


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for name in _git_env():
        env.pop(name, None)
    return env


def run(
    project: Path,
    *cmd: str,
    env: dict[str, str] | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run ``cmd`` in ``project``; stdout and stderr are captured as text."""
    full = _clean_env()
    trusted = [p for p in full.get("MISE_TRUSTED_CONFIG_PATHS", "").split(":") if p]
    full["MISE_TRUSTED_CONFIG_PATHS"] = ":".join([*trusted, str(project)])
    full["MISE_YES"] = "1"
    if env:
        full.update(env)
    return subprocess.run(
        cmd, cwd=project, env=full, capture_output=True, text=True, check=check
    )


def render(tmp_path: Path, **answers: object) -> Path:
    """Render the template into a fresh directory and make the first commit."""
    answers.setdefault("project_name", "demo")
    answers.setdefault("devkit_local_path", str(ROOT))
    project = tmp_path / "project"
    cmd = ["copier", "copy", "--trust", "--defaults", "--quiet", "--vcs-ref", "HEAD"]
    for key, value in answers.items():
        cmd += ["--data", f"{key}={_answer(value)}"]
    cmd += [str(ROOT), str(project)]
    done = subprocess.run(
        cmd, env=_clean_env(), capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, f"copier copy failed:\n{done.stdout}\n{done.stderr}"

    commit = [
        "git",
        "-c",
        "user.name=devkit",
        "-c",
        "user.email=devkit@example.com",
        "commit",
        "-m",
        "chore: bootstrap from devkit",
    ]
    run(project, "git", "add", "-A", check=True)
    first = run(project, *commit)
    if first.returncode != 0:  # a hook rewrote files, as it would for a developer
        run(project, "git", "add", "-A", check=True)
        run(project, *commit, check=True)
    return project


def commit_all(project: Path, message: str) -> None:
    """Stage everything and commit; retry once when a hook rewrote files."""
    commit = [
        "git",
        "-c",
        "user.name=devkit",
        "-c",
        "user.email=devkit@example.com",
        "commit",
        "-m",
        message,
    ]
    run(project, "git", "add", "-A", check=True)
    if run(project, *commit).returncode != 0:
        run(project, "git", "add", "-A", check=True)
        run(project, *commit, check=True)


def harness(*args: str) -> subprocess.CompletedProcess[str]:
    """Run ``mise exec -- harness <args>`` from the DevKit root, output captured."""
    return run(ROOT, "mise", "exec", "--", "harness", *args)


def junit_cases(report: Path, case_id: str) -> list[tuple[str, bool]]:
    """Return ``(name, passed)`` for each testcase of ``report`` named after ``case_id``.

    ``case_id`` is a criterion ID without dash (``ARC001``). A testcase matches when
    its name, ignoring subtests (the part after ``/``), starts with the ID, optionally
    preceded by ``Test`` or ``test_``. ``passed`` is true when the testcase has no
    ``failure``, ``error`` or ``skipped`` child.
    """
    pattern = re.compile(rf"^(Test|test_)?{re.escape(case_id)}(?!\d)")
    cases = []
    for case in ET.parse(report).getroot().iter("testcase"):
        name = case.get("name", "")
        if pattern.match(name.split("/")[0]):
            bad = any(
                case.find(tag) is not None for tag in ("failure", "error", "skipped")
            )
            cases.append((name, not bad))
    return cases
