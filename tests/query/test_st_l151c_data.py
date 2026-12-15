"""Checks on the STM32L15xxC and STM32L162xC data from ST ES0241 Rev 6 (data/st/stm32l1c)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0241_FILE = DATA_DIR / "st" / "stm32l1c" / "errata-es0241.yaml"

pytestmark = pytest.mark.skipif(not ES0241_FILE.is_file(), reason="ES0241 data absent")

DOC_ERRATA = {"2.2.5", "2.2.10", "2.4.2", "2.8.2", "2.13.7", "2.14.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0241"]


def test_es0241_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 66
    assert not DOC_ERRATA & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2024-08-02")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l1c-151c-")
        assert r.family == "stm32l1c"
        assert len(r.part_numbers) == 10
        assert not r.unverified_fields


def test_revision_spans(real):
    by = {r.source.section: r for r in _recs(real)}
    assert list(by["2.2.2"].affected_silicon_revisions) == ["A", "Z"]
    assert by["2.2.2"].fixed_in_revision == "Y"
    assert list(by["2.2.7"].affected_silicon_revisions) == ["A", "Z", "Y"]
    assert by["2.2.7"].fixed_in_revision == "X"
    assert list(by["2.2.9"].affected_silicon_revisions) == ["A", "Z", "Y", "X", "W"]
    assert by["2.2.9"].fixed_in_revision == "1"


def test_groups_stay_apart(real):
    assert real.find_chip("STM32L151RCT6").revision_map.source.document_id == "ES0241"
    assert real.find_chip("STM32L151RC-A").revision_map.source.document_id == "ES0240"
    assert real.find_chip("STM32L151QC").revision_map.source.document_id == "ES0240"
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32L151RCT6")["errata"]
    }
    assert "st-stm32l1c-151c-opamp-factory-trim-not-selectable" in ids
    assert not any(i.startswith("st-stm32l1-") for i in ids)
