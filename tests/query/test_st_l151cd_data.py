"""Checks on the STM32L15xxC/D/C-A and STM32L162xC/D/C-A data from ST ES0240 Rev 6."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0240_FILE = DATA_DIR / "st" / "stm32l1" / "errata-es0240.yaml"

pytestmark = pytest.mark.skipif(not ES0240_FILE.is_file(), reason="ES0240 data absent")

DOC_ERRATA = {"2.2.2", "2.4.2", "2.8.2", "2.13.7", "2.14.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0240"]


def test_es0240_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 75
    assert not DOC_ERRATA & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2024-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l1-151cd-")
        assert r.family == "stm32l1"
        assert len(r.part_numbers) == 24
        assert not r.unverified_fields


def test_revision_spans(real):
    by = {r.source.section: r for r in _recs(real)}
    assert list(by["2.2.4"].affected_silicon_revisions) == ["A"]
    assert by["2.2.4"].fixed_in_revision == "Z"
    assert list(by["2.2.7"].affected_silicon_revisions) == ["A", "Z"]
    assert by["2.2.7"].fixed_in_revision == "Y"
    assert list(by["2.2.9"].affected_silicon_revisions) == ["A", "Z", "Y"]
    assert by["2.2.9"].fixed_in_revision == "X"
    assert list(by["2.2.1"].affected_silicon_revisions) == ["A", "Z", "Y", "X", "1"]
    assert by["2.2.1"].fixed_in_revision is None


def test_parts_find_this_group(real):
    for part in ("STM32L151ZDT6", "STM32L162QC", "STM32L152VC-A"):
        chip = real.find_chip(part)
        assert chip.revision_map.source.document_id == "ES0240", part
    assert real.find_chip("STM32L151C6T6").revision_map.source.document_id == "ES0125"
    assert real.resolve_revision(real.find_chip("STM32L151ZD"), "0x1038").name == "X"
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32L151ZDT6")["errata"]
    }
    assert "st-stm32l1-151cd-rdp-level0-rewrite-mass-erase" in ids
    assert not any(i.startswith("st-stm32l1-151-") for i in ids)
