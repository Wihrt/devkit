"""Acceptance: GitOps deployment (GIT-001 to GIT-003) against a local bare git repository."""

import subprocess
from pathlib import Path

import pytest
import yaml
from conftest import render, run

FILE = "apps/demo/values.yaml"
KEY = ".app.image.tag"
COMMENT = "# managed by the release pipeline, keep the replica count in sync"


def _values(tag: str) -> str:
    return f"""\
{COMMENT}
replicas: 2
app:
  name: demo
  image:
    repository: ghcr.io/acme/demo
    tag: {tag}
  port: 8080
ingress:
  enabled: true
"""


def _git(*args: str, cwd: Path | None = None) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    )
    return done.stdout


def _make_bare(root: Path, tag: str) -> Path:
    """A bare repository with one commit on ``main`` holding the values file."""
    bare = root / "gitops.git"
    seed = root / "seed"
    _git("init", "--bare", "--initial-branch=main", str(bare))
    _git("init", "--initial-branch=main", str(seed))
    (seed / FILE).parent.mkdir(parents=True)
    (seed / FILE).write_text(_values(tag))
    _git("add", "-A", cwd=seed)
    _git(
        "-c", "user.name=seed", "-c", "user.email=seed@example.com",
        "commit", "-m", "chore: seed", cwd=seed,
    )  # fmt: skip
    _git("push", str(bare), "main", cwd=seed)
    return bare


def _file_on_main(bare: Path) -> str:
    return _git("--git-dir", str(bare), "show", f"main:{FILE}")


def _commit_count(bare: Path) -> int:
    return int(_git("--git-dir", str(bare), "rev-list", "--count", "main"))


@pytest.fixture
def gitops_repo(tmp_path):
    """A throwaway GitOps repository whose target key is ``0.0.1``."""
    return _make_bare(tmp_path / "old", "0.0.1")


@pytest.fixture
def gitops_repo_current(tmp_path):
    """The same repository, the target key already at ``1.2.3``."""
    return _make_bare(tmp_path / "current", "1.2.3")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return render(
        tmp_path_factory.mktemp("gitops"),
        stack="none",
        chart=False,
        ci="github",
        gitops=True,
        gitops_repo="https://example.invalid/gitops.git",
        gitops_file=FILE,
        gitops_key=KEY,
    )


def _deploy(project, bare, version="1.2.3", **extra):
    env = {
        "GITOPS_REPO": str(bare),
        "GITOPS_FILE": FILE,
        "GITOPS_KEY": KEY,
        "GITOPS_BRANCH": "main",
        "VERSION": version,
        **extra,
    }
    return run(project, "mise", "run", "deploy:gitops", env=env)


def test_GIT001_key_updated_by_a_direct_commit(project, gitops_repo):
    before = _file_on_main(gitops_repo)
    done = _deploy(project, gitops_repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _commit_count(gitops_repo) == 2
    after = _file_on_main(gitops_repo)
    doc = yaml.safe_load(after)
    assert doc["app"]["image"]["tag"] == "1.2.3"
    doc["app"]["image"]["tag"] = "0.0.1"
    assert doc == yaml.safe_load(before)
    assert COMMENT in after


def test_GIT002_same_version_creates_no_commit(project, gitops_repo_current):
    done = _deploy(project, gitops_repo_current)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _commit_count(gitops_repo_current) == 1


def test_GIT003_absent_key_stops_the_deployment(project, gitops_repo):
    before = _file_on_main(gitops_repo)
    done = _deploy(project, gitops_repo, GITOPS_KEY=".app.image.absent")
    assert done.returncode != 0
    assert ".app.image.absent" in done.stdout + done.stderr
    assert _commit_count(gitops_repo) == 1
    assert _file_on_main(gitops_repo) == before


def test_token_absent_from_outputs_and_commit(project, gitops_repo):
    token = "s3cr3t-jeton-de-test"
    done = _deploy(project, gitops_repo, GITOPS_TOKEN=token)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _commit_count(gitops_repo) == 2  # the scenario really committed
    assert token not in done.stdout + done.stderr
    assert token not in _git("--git-dir", str(gitops_repo), "show", "main")
    assert token not in (gitops_repo / "config").read_text()
