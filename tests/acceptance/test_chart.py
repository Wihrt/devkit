"""Acceptance: chart ([GAB-002] chart profiles, [GAB-005] chart mutation)."""

import json
from pathlib import Path

import pytest
from conftest import render, run

NAME = "demo"
CHART_ONLY = {"stack": "none", "chart": True, "ci": "github", "project_name": NAME}
GO_CHART = {"stack": "go", "chart": True, "ci": "github", "project_name": NAME}


@pytest.fixture(scope="module")
def chart_only(tmp_path_factory):
    """One rendered chart-only project shared by the GAB-002 and GAB-005 tests."""
    return render(tmp_path_factory.mktemp("chart"), **CHART_ONLY)


def _chart_killed(project: Path, name: str = NAME) -> int:
    report = project / ".tdd" / f"mutation-helm-{name}" / "mutation-report.json"
    assert report.is_file(), "no chart mutation report"
    return json.loads(report.read_text())["tally"]["killed"]


def _go_killed(project: Path) -> int:
    report = project / ".tdd" / "mutation-go.json"
    assert report.is_file(), "no go mutation report"
    return json.loads(report.read_text())["mutants_killed"]


def test_GAB002_chart_seul_check_vert_et_arbre_propre(chart_only):
    check = run(chart_only, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(chart_only, "git", "status", "--porcelain").stdout == ""
    assert _chart_killed(chart_only) >= 1


def test_GAB002_go_avec_chart_check_vert_et_arbre_propre(tmp_path):
    project = render(tmp_path, **GO_CHART)
    check = run(project, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(project, "git", "status", "--porcelain").stdout == ""
    assert _go_killed(project) >= 1
    assert _chart_killed(project) >= 1


def test_GAB002_chart_autre_nom_check_vert_et_arbre_propre(tmp_path):
    project = render(tmp_path, **{**CHART_ONLY, "project_name": "mon-app"})
    check = run(project, "mise", "run", "check")
    assert check.returncode == 0, check.stdout + check.stderr
    assert run(project, "git", "status", "--porcelain").stdout == ""
    assert _chart_killed(project, "mon-app") >= 1


def test_GAB005_mutation_du_chart_tue_des_mutants(chart_only):
    mutation = run(chart_only, "mise", "run", "mutation", env={"MUTATION_FULL": "1"})
    assert mutation.returncode == 0, mutation.stdout + mutation.stderr
    assert _chart_killed(chart_only) >= 1
