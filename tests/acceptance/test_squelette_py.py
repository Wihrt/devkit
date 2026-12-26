"""Acceptance: Python skeleton ([GAB-001], [GAB-002], [GAB-003], [GAB-004], [GAB-005], profile stack=python)."""

import json
import re
from pathlib import Path

import pytest
from conftest import commit_all, junit_cases, qg, render, run

PY = {"stack": "python", "chart": False, "ci": "github", "scaffold": True}
ARC = ["ARC001", "ARC002", "ARC003"]
FAC = ["FAC001", "FAC002", "FAC003", "FAC004", "FAC005"]


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """One pristine rendered Python project shared by the read-only tests."""
    return render(tmp_path_factory.mktemp("py"), **PY)


def _killed(project: Path) -> int:
    report = project / "coverage" / "gremlins" / "gremlins.json"
    assert report.is_file(), "no mutation report"
    return json.loads(report.read_text())["summary"]["zapped"]


def test_GAB001_harnais_reconnait_la_pile_python(project):
    out = qg("local", "stack", "--repo", str(project))
    assert out.returncode == 0, out.stdout + out.stderr
    assert ". stack=stack-py-app image=yes" in out.stdout.splitlines()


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
    project = render(tmp_path, **PY)
    run(project, "git", "switch", "-c", "feat/violation", check=True)
    domain = project / "src" / "demo" / "domain"
    assert domain.is_dir(), "src/demo/domain is missing"
    (domain / "violation.py").write_text(
        "import pytest\n\n\ndef marker() -> str:\n    return pytest.__name__\n"
    )
    commit_all(project, "feat: add violating module")
    assert run(project, "git", "status", "--porcelain").stdout == ""
    imported = run(
        project, "mise", "exec", "--", "uv", "run", "python", "-c",
        "import demo.domain.violation",
    )  # fmt: skip
    assert imported.returncode == 0, imported.stdout + imported.stderr

    check = run(project, "mise", "run", "check")
    assert check.returncode != 0
    assert re.search(r"test_ARC001", check.stdout + check.stderr)


def test_GAB005_couverture_et_mutation_jugent_le_squelette(project):
    test = run(project, "mise", "run", "test")
    assert test.returncode == 0, test.stdout + test.stderr
    gate = qg(
        "gate", "coverage", "--task", "test", "--repo", str(project),
        "--coverage", ".tdd/cover/py.lcov",
    )  # fmt: skip
    assert gate.stdout.strip().splitlines()[-1] == "PASS", gate.stdout + gate.stderr
    mutation = run(project, "mise", "run", "mutation", env={"MUTATION_FULL": "1"})
    assert mutation.returncode == 0, mutation.stdout + mutation.stderr
    assert _killed(project) >= 1


def test_nom_avec_tiret_donne_un_paquet_importable(tmp_path):
    project = render(tmp_path, project_name="mon-app", **PY)
    assert (project / "src" / "mon_app").is_dir()
    check = run(project, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(project, "git", "status", "--porcelain").stdout == ""
