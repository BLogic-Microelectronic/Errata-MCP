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


def test_spread_is_even_and_respects_sizes():
    import random

    counts = _module()._spread(60, [1, 1, 5, 40, 40, 40], random.Random(1))
    assert sum(counts) == 60
    assert counts[:2] == [1, 1]
    assert max(counts) - min(c for c, n in zip(counts, [1, 1, 5, 40, 40, 40]) if n > 5) <= 1


def test_pick_by_document_and_family():
    files = {
        "data/v/fam1/errata-a.yaml": [
            {"id": f"a{i}", "source": {"document_id": "A1" if i < 2 else "A2"}}
            for i in range(6)
        ],
        "data/v/other/errata-b.yaml": [{"id": "b0", "source": {"document_id": "B"}}],
    }
    mod = _module()
    entries = mod.pick(
        files, docs=None, per_doc=1, seed=3, families=["fam*"], by_document=True, total=4
    )
    assert {e["document_id"] for e in entries} == {"A1", "A2"}
    assert len(entries) == 4
    assert sum(e["document_id"] == "A1" for e in entries) == 2


def test_only_nordic_errata_pages_are_fetched():
    mod = _module()
    assert mod._is_nordic_page(
        "https://docs.nordicsemi.com/r/bundle/errata_nrf52805_rev2/page/err/nrf52805/rev2/latest/anomaly_805_15.html"
    )
    assert not mod._is_nordic_page("https://example.com/anomaly.html")
    assert not mod._is_nordic_page("http://docs.nordicsemi.com/r/bundle/errata_x/page/err/a.html")
