"""Acceptance: GitOps deployment ([GIT-001], [GIT-002], [GIT-003]) against a local bare git repository."""

import base64
import gzip
import http.server
import os
import shutil
import ssl
import subprocess
import threading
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


TOKEN = "s3cr3t-jeton-de-test"
AMBIENT_TOKEN = "WRONG-ambient-token"


def _cgi_handler(root: Path, token: str):
    """Smart-HTTP git server: ``git http-backend`` behind HTTP Basic auth."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _body(self) -> bytes:
            if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
                data = b""
                while True:
                    size = int(self.rfile.readline().strip() or b"0", 16)
                    if size == 0:
                        self.rfile.readline()
                        break
                    data += self.rfile.read(size)
                    self.rfile.readline()
            else:
                data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            return data

        def _authorized(self) -> bool:
            header = self.headers.get("Authorization", "")
            if not header.startswith("Basic "):
                return False
            try:
                _, _, password = base64.b64decode(header[6:]).decode().partition(":")
            except ValueError:
                return False
            return password == token

        def _serve(self):
            body = self._body()
            if not self._authorized():
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="git"')
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            path, _, query = self.path.partition("?")
            env = {
                "PATH": os.environ["PATH"],
                "GIT_HTTP_EXPORT_ALL": "1",
                "GIT_PROJECT_ROOT": str(root),
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "REQUEST_METHOD": self.command,
                "PATH_INFO": path,
                "QUERY_STRING": query,
                "CONTENT_TYPE": self.headers.get("Content-Type", ""),
                "CONTENT_LENGTH": str(len(body)),
                "REMOTE_USER": "x-access-token",
                "REMOTE_ADDR": "127.0.0.1",
            }
            done = subprocess.run(
                ["git", "http-backend"],
                input=body,
                env=env,
                capture_output=True,
                check=False,
            )
            head, _, payload = done.stdout.partition(b"\r\n\r\n")
            status, headers = 200, []
            for line in head.decode().split("\r\n"):
                name, _, value = line.partition(":")
                if name.lower() == "status":
                    status = int(value.split()[0])
                elif name:
                    headers.append((name, value.strip()))
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_GET = do_POST = _serve

    return Handler


@pytest.fixture
def https_git_server(tmp_path, gitops_repo):
    """A local HTTPS git server for ``gitops_repo``.

    Yields ``(url, ca_file)``; the server needs the token as Basic password.
    """
    assert shutil.which("openssl"), "openssl is required"
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key), "-out", str(cert), "-days", "1",
            "-subj", "/CN=localhost",
            "-addext", "subjectAltName=IP:127.0.0.1,DNS:localhost",
        ],
        check=True,
        capture_output=True,
    )  # fmt: skip
    _git("--git-dir", str(gitops_repo), "config", "http.receivepack", "true")
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), _cgi_handler(gitops_repo.parent, TOKEN)
    )
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        yield f"https://127.0.0.1:{port}/{gitops_repo.name}", cert
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=10)


def _ls_remote(url: str, ca: Path, *config: str) -> subprocess.CompletedProcess[str]:
    cmd = ["git"]
    for entry in config:
        cmd += ["-c", entry]
    return subprocess.run(
        [*cmd, "ls-remote", url],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": os.environ["PATH"],
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_SSL_CAINFO": str(ca),
            "GIT_TERMINAL_PROMPT": "0",
        },
    )


def test_https_token_wins_over_ambient_configuration(
    project, gitops_repo, https_git_server, tmp_path
):
    url, ca = https_git_server
    # Arrange: the server really demands the token.
    assert _ls_remote(url, ca).returncode != 0
    basic = base64.b64encode(f"x-access-token:{TOKEN}".encode()).decode()
    good = _ls_remote(url, ca, f"http.extraheader=Authorization: Basic {basic}")
    assert good.returncode == 0, good.stderr
    assert "refs/heads/main" in good.stdout

    prefix = url.rsplit("/", 1)[0] + "/"
    hostile = tmp_path / "hostile.gitconfig"
    hostile.write_text(
        f'[url "{prefix.replace("https://", f"https://x-access-token:{AMBIENT_TOKEN}@")}"]\n'
        f"\tinsteadOf = {prefix}\n"
    )
    done = _deploy(
        project,
        url,
        GITOPS_TOKEN=TOKEN,
        GIT_SSL_CAINFO=str(ca),
        GIT_CONFIG_GLOBAL=str(hostile),
    )
    output = done.stdout + done.stderr
    assert done.returncode == 0, output
    assert _commit_count(gitops_repo) == 2
    doc = yaml.safe_load(_file_on_main(gitops_repo))
    assert doc["app"]["image"]["tag"] == "1.2.3"
    assert TOKEN not in output
    assert AMBIENT_TOKEN not in output
    assert TOKEN not in _git("--git-dir", str(gitops_repo), "show", "main")
    assert TOKEN not in (gitops_repo / "config").read_text()


@pytest.mark.parametrize("kind", ["parent_segment", "absolute"])
def test_file_outside_repository_is_refused(project, gitops_repo, tmp_path, kind):
    outside = tmp_path / "outside.yaml"
    outside.write_text("app:\n  image:\n    tag: 0.0.1\n")
    # gitops_repo/clone sits under tmp_path/old; ../outside.yaml is only
    # meaningful relative to the clone, so the file is also planted one level up.
    planted = tmp_path / "old" / "outside.yaml"
    planted.write_text(outside.read_text())
    given = "../outside.yaml" if kind == "parent_segment" else str(outside)
    before = _file_on_main(gitops_repo)
    done = _deploy(project, gitops_repo, GITOPS_FILE=given)
    assert done.returncode != 0
    assert "GITOPS_FILE" in done.stdout + done.stderr
    assert _commit_count(gitops_repo) == 1
    assert _file_on_main(gitops_repo) == before
    assert outside.read_text() == "app:\n  image:\n    tag: 0.0.1\n"
    assert planted.read_text() == outside.read_text()


@pytest.mark.parametrize(
    "key",
    [
        '.app.image.tag | load("/etc/hostname")',
        '.app.image.tag\n| load("/etc/hostname")',
    ],
    ids=["single_line", "multi_line"],
)
def test_key_that_is_not_a_plain_path_is_refused(project, gitops_repo, key):
    before = _file_on_main(gitops_repo)
    done = _deploy(project, gitops_repo, GITOPS_KEY=key)
    assert done.returncode != 0, done.stdout + done.stderr
    assert "GITOPS_KEY" in done.stdout + done.stderr
    assert _commit_count(gitops_repo) == 1
    assert _file_on_main(gitops_repo) == before
