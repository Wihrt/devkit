"""Acceptance: publication ([PUB-001] image, [PUB-002] chart) against a local OCI registry."""

import json
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from conftest import render, run

# Docker Hub rate-limits anonymous pulls of ``registry:2``; the Google mirror
# serves the same image, pinned here by its index digest.
REGISTRY_IMAGE = (
    "mirror.gcr.io/library/registry:2"
    "@sha256:a3d8aaa63ed8681a604f1dea0aa03f100d5895b6a58ace528858a7b332415373"
)
VERSION = "1.2.3"


def _docker(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, check=False
    )


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get(url: str, timeout: float = 2) -> tuple[int, str]:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.status, resp.read().decode()


@pytest.fixture
def registry():
    """A throwaway local OCI registry; yields ``127.0.0.1:<port>``."""
    started = _docker("run", "-d", "--rm", "-p", "127.0.0.1::5000", REGISTRY_IMAGE)
    assert started.returncode == 0, started.stdout + started.stderr
    container = started.stdout.strip()
    pushed: list[str] = []
    try:
        mapping = _docker("port", container, "5000/tcp").stdout.split()[0]
        host = f"127.0.0.1:{mapping.rsplit(':', 1)[1]}"
        deadline = time.monotonic() + 30
        while True:
            try:
                if _get(f"http://{host}/v2/")[0] == 200:
                    break
            except OSError:
                pass
            assert time.monotonic() < deadline, "local registry did not come up"
            time.sleep(0.3)
        yield host, pushed
    finally:
        _docker("rm", "-f", container)
        for image in pushed:
            _docker("rmi", "-f", image)


def _publish_env(host: str, **extra: str) -> dict[str, str]:
    return {"IMAGE_REPOSITORY": f"{host}/demo", "VERSION": VERSION, **extra}


@pytest.mark.parametrize("stack", ["go", "python"])
def test_PUB001_published_image_serves_hello(tmp_path, registry, stack):
    host, pushed = registry
    project = render(tmp_path, stack=stack, chart=False, ci="github")
    image = f"{host}/demo:{VERSION}"
    pushed.append(image)

    published = run(project, "mise", "run", "publish:image", env=_publish_env(host))
    assert published.returncode == 0, published.stdout + published.stderr

    _, body = _get(f"http://{host}/v2/demo/tags/list")
    assert VERSION in json.loads(body)["tags"]

    _docker("rmi", "-f", image)
    pulled = _docker("pull", image)
    assert pulled.returncode == 0, pulled.stdout + pulled.stderr

    port = _free_port()
    started = _docker(
        "run", "-d", "--rm", "-e", "GREETING=bonjour", "-e", "PORT=8080",
        "-p", f"127.0.0.1:{port}:8080", image,
    )  # fmt: skip
    assert started.returncode == 0, started.stdout + started.stderr
    container = started.stdout.strip()
    try:
        deadline = time.monotonic() + 30
        answer = None
        while time.monotonic() < deadline:
            try:
                answer = _get(f"http://127.0.0.1:{port}/hello")[1]
                break
            except OSError:
                time.sleep(0.3)
        assert answer is not None, _docker("logs", container).stdout
        assert "bonjour" in answer
    finally:
        _docker("rm", "-f", container)


def _pull_chart(project: Path, host: str, dest: Path, name: str = "demo"):
    return run(
        project, "mise", "exec", "--", "helm", "pull",
        f"oci://{host}/charts/{name}", "--version", VERSION, "--plain-http",
        "--destination", str(dest),
    )  # fmt: skip


@pytest.mark.parametrize("ci", ["github", "gitlab"])
def test_PUB002_published_chart_deploys_same_version_image(tmp_path, registry, ci):
    host, _ = registry
    project = render(tmp_path, ci=ci, github_owner="acme", stack="go", chart=True)
    repository = f"{host}/demo"
    env = _publish_env(
        host, HELM_REGISTRY=f"oci://{host}/charts", HELM_PLAIN_HTTP="true"
    )

    published = run(project, "mise", "run", "publish:helm", env=env)
    assert published.returncode == 0, published.stdout + published.stderr

    dest = tmp_path / "pulled"
    dest.mkdir()
    pulled = _pull_chart(project, host, dest)
    assert pulled.returncode == 0, pulled.stdout + pulled.stderr
    archive = next(dest.glob("*.tgz"))
    rendered = run(project, "mise", "exec", "--", "helm", "template", str(archive))
    assert rendered.returncode == 0, rendered.stdout + rendered.stderr

    deployments = [
        doc
        for doc in yaml.safe_load_all(rendered.stdout)
        if doc and doc.get("kind") == "Deployment"
    ]
    assert deployments
    images = [
        c["image"]
        for d in deployments
        for c in d["spec"]["template"]["spec"]["containers"]
    ]
    assert images == [f"{repository}:{VERSION}"]
    assert run(project, "git", "status", "--porcelain").stdout == ""


def test_review_registry_defaults_lowercase(tmp_path):
    project = render(
        tmp_path, ci="github", github_owner="Wihrt", stack="go", chart=True
    )
    image = run(project, "mise", "exec", "--", "printenv", "IMAGE_REPOSITORY")
    chart = run(project, "mise", "exec", "--", "printenv", "HELM_REGISTRY")
    assert image.stdout.strip() == "ghcr.io/wihrt/demo"
    assert chart.stdout.strip() == "oci://ghcr.io/wihrt/charts"


def test_review_chart_only_publishes_without_image(tmp_path, registry, monkeypatch):
    monkeypatch.delenv("IMAGE_REPOSITORY", raising=False)
    host, _ = registry
    project = render(
        tmp_path, ci="github", github_owner="acme", stack="none", chart=True
    )
    default = run(project, "mise", "exec", "--", "printenv", "IMAGE_REPOSITORY")
    assert default.returncode != 0, default.stdout
    env = {
        "HELM_REGISTRY": f"oci://{host}/charts",
        "VERSION": VERSION,
        "HELM_PLAIN_HTTP": "true",
    }

    published = run(project, "mise", "run", "publish:helm", env=env)
    assert published.returncode == 0, published.stdout + published.stderr

    dest = tmp_path / "pulled"
    dest.mkdir()
    pulled = _pull_chart(project, host, dest)
    assert pulled.returncode == 0, pulled.stdout + pulled.stderr
