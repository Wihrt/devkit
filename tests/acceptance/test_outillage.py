"""Acceptance: tooling generated in a project ([GAB-002], [GAB-006])."""

import os
import subprocess

import pytest
from conftest import ROOT, render, run

NO_STACK = {"stack": "none", "chart": False}


@pytest.mark.parametrize("ci", ["github", "gitlab"])
def test_GAB002_check_vert_sans_pile_ni_chart(tmp_path, ci):
    project = render(tmp_path, ci=ci, **NO_STACK)
    check = run(project, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(project, "git", "status", "--porcelain").stdout == ""


def _remote_has(sha: str) -> bool:
    out = subprocess.run(
        ["git", "branch", "-r", "--contains", sha],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(out.stdout.strip())


def _head() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


DEVKIT_REPO = os.environ.get("DEVKIT_REPO", "https://github.com/Wihrt/devkit.git")
DEVKIT_REF = os.environ.get("DEVKIT_REF") or _head()


@pytest.mark.skipif(
    not _remote_has(DEVKIT_REF),
    reason=f"commit {DEVKIT_REF} is not on the remote: git:: includes cannot resolve it",
)
def test_GAB002_check_vert_includes_git(tmp_path):
    project = render(
        tmp_path,
        ci="github",
        devkit_local_path="",
        devkit_repo=DEVKIT_REPO,
        devkit_ref=DEVKIT_REF,
        **NO_STACK,
    )
    check = run(project, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(project, "git", "status", "--porcelain").stdout == ""


def test_GAB006_message_non_conventionnel_refuse(tmp_path):
    project = render(tmp_path, **NO_STACK)
    setup = run(project, "mise", "run", "setup")
    assert setup.returncode == 0, setup.stdout + setup.stderr
    run(project, "git", "switch", "-c", "travail", check=True)
    # In the repository's own config: cog reads the identity there, and a CI runner has no global one.
    run(project, "git", "config", "user.name", "devkit", check=True)
    run(project, "git", "config", "user.email", "devkit@example.com", check=True)

    def head() -> str:
        return run(project, "git", "rev-parse", "HEAD", check=True).stdout

    before = head()
    ok = run(project, "git", "commit", "--allow-empty", "-m", "chore: mise à jour")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    after_ok = head()
    assert after_ok != before

    run(project, "git", "commit", "--allow-empty", "-m", "mise à jour")
    assert head() == after_ok


def test_scaffold_non_ne_genere_pas_de_code(tmp_path):
    project = render(tmp_path, stack="go", chart=True, scaffold=False)
    assert (project / "mise.toml").is_file()
    for name in ("cmd", "src", "Dockerfile", "charts", "go.mod"):
        assert not (project / name).exists(), name
