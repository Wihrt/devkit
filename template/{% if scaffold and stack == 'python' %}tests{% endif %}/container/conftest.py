"""Boundary tests: they run the container image the repository's compose.yaml builds.

This file is the only one that starts the product. `start` builds and starts one instance
(one Compose project of its own, instrumented by compose.cover.yaml) and ends it with SIGTERM,
so that it writes its coverage, then removes everything it made, also when a test fails.
"""

import os
import secrets
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GREETING = "Hello from the boundary tests"


def compose(project: str, *args: str, env: dict[str, str] | None = None, check: bool = True) -> str:
    """Run docker compose on the instrumented product and return its output."""
    files = ["-f", str(ROOT / "compose.yaml"), "-f", str(ROOT / "compose.cover.yaml")]
    done = subprocess.run(
        ["docker", "compose", "-p", project, *files, *args],
        cwd=ROOT,
        env={**os.environ, **(env or {})},
        capture_output=True,
        text=True,
        check=False,
    )
    assert not check or done.returncode == 0, f"compose {args[0]}: {done.stdout}{done.stderr}"
    return done.stdout + done.stderr


@dataclass(frozen=True)
class Product:
    """One started instance of the application."""

    project: str
    url: str

    def get(self, path: str) -> tuple[int, str]:
        try:
            with urllib.request.urlopen(self.url + path, timeout=5) as response:
                return response.status, response.read().decode()
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode()

    def logs(self) -> str:
        return compose(self.project, "logs", "--no-log-prefix", "app")

    def container_id(self) -> str:
        return compose(self.project, "ps", "-a", "-q", "app").strip()

    def run_image(self, *env: str) -> subprocess.CompletedProcess[str]:
        """Run the image this product was built from, alone, with exactly the variables env."""
        image = compose(self.project, "config", "--images").split()[0]
        measure = ROOT / ".tdd" / "cover" / "raw"
        command = [
            "docker", "run", "--rm", "--read-only", "--cap-drop", "ALL",
            "-e", "COVERAGE_PROCESS_START=/app/.coveragerc", "-e", "COVERAGE_FILE=/cover/.coverage",
            "-v", f"{measure}:/cover",
        ]  # fmt: skip
        for variable in env:
            command += ["-e", variable]
        return subprocess.run([*command, image], capture_output=True, text=True, check=False)


def wait_until_answering(product: Product) -> None:
    deadline = time.monotonic() + 30
    while True:
        try:
            product.get("/hello")
            return
        except OSError as err:
            if time.monotonic() > deadline:
                raise AssertionError(f"the product does not answer: {err}") from err
            time.sleep(0.2)


@contextmanager
def started(**env: str) -> Iterator[Product]:
    run = os.environ.get("GITHUB_RUN_ID", "") + os.environ.get("CI_JOB_ID", "")
    project = f"boundary-{run}-{secrets.token_hex(4)}".lower()
    variables = {"GREETING": GREETING, "APP_PORT": "0", **env}
    try:
        compose(project, "up", "-d", "--build", "--wait", env=variables)
        port = variables.get("PORT", "8080")
        host = compose(project, "port", "app", port, env=variables).strip()
        product = Product(project, "http://127.0.0.1:" + host.rsplit(":", 1)[1])
        wait_until_answering(product)
        yield product
    finally:
        # Best effort: a failed teardown must neither skip `down` nor hide the error of the test.
        compose(project, "stop", "-t", "20", check=False)  # SIGTERM: the measure is written
        compose(project, "down", "-v", "--remove-orphans", "--rmi", "local", check=False)


@pytest.fixture(scope="session")
def product() -> Iterator[Product]:
    with started() as shared:
        yield shared


@pytest.fixture
def start() -> Callable[..., AbstractContextManager[Product]]:
    return started
