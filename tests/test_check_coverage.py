"""Tests for the per-module coverage gate (``scripts/check_coverage.py``)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "check_coverage.py"


@pytest.fixture(scope="module")
def check_coverage() -> ModuleType:
    """Load the script; it lives outside the packages."""
    spec = importlib.util.spec_from_file_location("check_coverage", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def report(**percentages: float) -> dict[str, dict[str, dict[str, float]]]:
    """Build the part of ``coverage.json`` the script reads."""
    return {
        name: {"summary": {"percent_covered": percent}}
        for name, percent in percentages.items()
    }


def test_minimum_is_the_one_of_the_quality_scale(check_coverage) -> None:
    assert check_coverage.MINIMUM == 95.0


@pytest.mark.parametrize(
    ("percent", "passes"),
    [
        (100.0, True),
        (95.01, True),
        (95.0, False),  # exactly 95 % is not more than 95 %
        (94.99, False),
        (0.0, False),
    ],
)
def test_a_module_must_be_covered_above_the_minimum(
    check_coverage, percent: float, passes: bool
) -> None:
    failing = check_coverage.modules_not_above(report(a=100.0, b=percent))
    assert (failing == {}) is passes
    assert failing in ({}, {"b": percent})


def test_every_module_counts_not_only_the_sum(check_coverage) -> None:
    """A single module with a gap is found even if all others are perfect."""
    files = report(**{f"m{i}": 100.0 for i in range(20)}, weak=80.0)
    assert check_coverage.modules_not_above(files) == {"weak": 80.0}


def run(check_coverage, monkeypatch, tmp_path: Path, files, capsys) -> tuple[int, str]:
    """Run ``main`` on a report written to a temporary file."""
    path = tmp_path / "coverage.json"
    if files is not None:
        path.write_text(json.dumps({"files": files}), encoding="utf-8")
    monkeypatch.setattr(check_coverage, "REPORT", path)
    return check_coverage.main(), capsys.readouterr().out


def test_main_succeeds_above_the_minimum(
    check_coverage, monkeypatch, tmp_path, capsys
) -> None:
    code, out = run(
        check_coverage, monkeypatch, tmp_path, report(a=99.0, b=95.5), capsys
    )
    assert code == 0
    assert "All 2 modules are covered more than 95 %" in out


def test_main_names_the_modules_that_fail(
    check_coverage, monkeypatch, tmp_path, capsys
) -> None:
    code, out = run(
        check_coverage, monkeypatch, tmp_path, report(a=99.0, b=95.0, c=70.5), capsys
    )
    assert code == 1
    assert "b: 95.00 % (must be more than 95 %)" in out
    assert "c: 70.50 % (must be more than 95 %)" in out
    assert "a:" not in out


def test_main_reports_a_missing_report(
    check_coverage, monkeypatch, tmp_path, capsys
) -> None:
    code, out = run(check_coverage, monkeypatch, tmp_path, None, capsys)
    assert code == 2
    assert "not found" in out
