"""Every sample-check report in reports/sample-checks/ agrees with the data.

A report lists records a person or agent read against their source document,
with a verdict for each. The test fails when a verdict is missing, a mismatch
has no note, a record no longer exists, or a record marked "match" has changed
since it was checked (check it again and update the report).
"""

from __future__ import annotations

import importlib.util
import sys
from functools import cache
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
REPORTS = sorted((ROOT / "reports" / "sample-checks").glob("*.yaml"))


@cache
def _module():
    spec = importlib.util.spec_from_file_location(
        "sample_check", ROOT / "importers" / "sample_check.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sample_check"] = mod
    spec.loader.exec_module(mod)
    return mod


@cache
def _files():
    return _module().records_by_file()


def test_there_is_at_least_one_report():
    assert REPORTS


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_report_agrees_with_the_data(path):
    report = yaml.safe_load(path.read_text())
    assert _module().problems(report, _files()) == []


def test_unverifiable_needs_a_note():
    files = _files()
    rid = next(r["id"] for records in files.values() for r in records)
    report = {
        "checked_on": "2026-12-15",
        "seed": 1,
        "entries": [{"record": rid, "verdict": "unverifiable", "note": None}],
    }
    assert any("unverifiable" in p for p in _module().problems(report, files))
    report["entries"][0]["note"] = "the table's columns were lost in the copy"
    assert _module().problems(report, files) == []
