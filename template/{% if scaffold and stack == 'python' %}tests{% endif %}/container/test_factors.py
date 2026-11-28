import subprocess
import time
from collections.abc import Callable
from contextlib import AbstractContextManager

from conftest import Product, compose

Start = Callable[..., AbstractContextManager[Product]]


def test_FAC001_listens_on_PORT(start: Start) -> None:
    with start(PORT="9090") as other:
        assert other.get("/hello")[0] == 200


def test_FAC002_a_missing_GREETING_stops_the_start(product: Product) -> None:
    stopped = product.run_image("PORT=8080")
    assert stopped.returncode != 0
    assert "GREETING" in stopped.stdout + stopped.stderr


def test_FAC003_logs_go_to_standard_output(start: Start) -> None:
    with start() as other:
        other.get("/hello")
        deadline = time.monotonic() + 5
        while '"path": "/hello"' not in other.logs():
            assert time.monotonic() < deadline, f"no log line for the request in {other.logs()!r}"
            time.sleep(0.1)


def test_FAC004_SIGTERM_stops_cleanly(start: Start) -> None:
    with start() as other:
        compose(other.project, "stop", "-t", "20")
        state = subprocess.run(
            ["docker", "inspect", "-f", "{{.State.ExitCode}}", other.container_id()],
            capture_output=True,
            text=True,
            check=True,
        )
        # 137 means killed at the end of the delay, 143 that SIGTERM was not handled.
        assert state.stdout.strip() == "0"


def test_FAC005_no_local_state(product: Product) -> None:
    assert product.get("/hello")[0] == 200
    rows = compose(product.project, "top", "app").strip().splitlines()
    # docker top prints a header then one row per process: the user is its first column.
    assert rows[-1].split()[0] not in {"root", "0"}
    written = subprocess.run(
        ["docker", "cp", "/etc/hostname", product.container_id() + ":/state"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert written.returncode != 0, "a file was written in the root filesystem"
