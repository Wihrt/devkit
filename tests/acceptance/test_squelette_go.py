"""Acceptance: Go skeleton ([GAB-001], [GAB-002], [GAB-003], [GAB-004], [GAB-005], profile stack=go)."""

import json
import re
from pathlib import Path

import pytest
from conftest import junit_cases, qg, render, run

GO = {"stack": "go", "chart": False, "ci": "github"}
ARC = ["ARC001", "ARC002", "ARC003"]
FAC = ["FAC001", "FAC002", "FAC003", "FAC004", "FAC005"]


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """One pristine rendered Go project shared by the read-only tests."""
    return render(tmp_path_factory.mktemp("go"), **GO)


def _killed(project: Path) -> int:
    report = project / ".tdd" / "mutation-go.json"
    assert report.is_file(), "no mutation report"
    return json.loads(report.read_text())["mutants_killed"]


def test_GAB001_harnais_reconnait_la_pile_go(project):
    out = qg("local", "stack", "--repo", str(project))
    assert out.returncode == 0, out.stdout + out.stderr
    assert ". stack=stack-go-app image=yes" in out.stdout.splitlines()


def test_GAB002_check_vert_et_arbre_propre(project):
    check = run(project, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(project, "git", "status", "--porcelain").stdout == ""
    assert _killed(project) >= 1


def test_GAB003_socle_d_application_execute(project):
    test = run(project, "mise", "run", "test")
    assert test.returncode == 0, test.stdout + test.stderr
    for report, ids in ((".tdd/junit.xml", ARC), (".tdd/container.xml", FAC)):
        for case_id in ids:
            assert (project / report).is_file(), f"{report} not written"
            cases = junit_cases(project / report, case_id)
            assert cases, f"{case_id} absent from {report}"
            assert all(ok for _, ok in cases), f"{case_id} not passing in {report}"


def test_GAB004_violation_d_architecture_fait_echouer_check(tmp_path):
    project = render(tmp_path, **GO)
    run(project, "git", "switch", "-c", "feat/violation", check=True)
    package = project / "internal" / "domain" / "violation"
    package.mkdir(parents=True)
    (package / "violation.go").write_text(
        'package violation\n\nimport "github.com/google/uuid"\n\n'
        "func NewID() string { return uuid.NewString() }\n"
    )
    for cmd in (
        ("go", "get", "github.com/google/uuid"),
        ("go", "mod", "tidy"),
    ):
        done = run(project, "mise", "exec", "--", *cmd)
        assert done.returncode == 0, done.stdout + done.stderr
    build = run(project, "mise", "exec", "--", "go", "build", "./...")
    assert build.returncode == 0, build.stdout + build.stderr
    commit = [
        "git",
        "-c",
        "user.name=devkit",
        "-c",
        "user.email=devkit@example.com",
        "commit",
        "-m",
        "feat: add violating package",
    ]
    run(project, "git", "add", "-A", check=True)
    if run(project, *commit).returncode != 0:  # a hook rewrote files
        run(project, "git", "add", "-A", check=True)
        run(project, *commit, check=True)
    assert run(project, "git", "status", "--porcelain").stdout == ""

    check = run(project, "mise", "run", "check")
    assert check.returncode != 0
    assert re.search(r"TestARC001", check.stdout + check.stderr)


def test_GAB005_couverture_et_mutation_jugent_le_squelette(project):
    test = run(project, "mise", "run", "test")
    assert test.returncode == 0, test.stdout + test.stderr
    gate = qg(
        "gate", "coverage", "--task", "test", "--repo", str(project),
        "--coverage", ".tdd/cover/go.txt",
    )  # fmt: skip
    assert gate.stdout.strip().splitlines()[-1] == "PASS", gate.stdout + gate.stderr
    mutation = run(project, "mise", "run", "mutation", env={"MUTATION_FULL": "1"})
    assert mutation.returncode == 0, mutation.stdout + mutation.stderr
    assert _killed(project) >= 1
