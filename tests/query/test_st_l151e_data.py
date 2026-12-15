"""Checks on the STM32L15xxE, STM32L15xVD-X and STM32L162xE/VD-X data from ST ES0242 Rev 7."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0242_FILE = DATA_DIR / "st" / "stm32l1e" / "errata-es0242.yaml"

pytestmark = pytest.mark.skipif(not ES0242_FILE.is_file(), reason="ES0242 data absent")

DOC_ERRATA = {"2.4.2", "2.7.2", "2.12.7", "2.13.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0242"]


def test_es0242_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 62
    assert not DOC_ERRATA & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2024-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l1e-151e-")
        assert r.family == "stm32l1e"
        assert len(r.part_numbers) == 14
        assert not r.unverified_fields


def test_revision_spans(real):
    by = {r.source.section: r for r in _recs(real)}
    assert list(by["2.2.1"].affected_silicon_revisions) == ["A"]
    assert by["2.2.1"].fixed_in_revision == "1"
    assert list(by["2.2.4"].affected_silicon_revisions) == ["A", "1", "Z"]
    assert by["2.2.4"].fixed_in_revision is None


def test_groups_stay_apart(real):
    assert real.find_chip("STM32L151VD-X").revision_map.source.document_id == "ES0242"
    assert real.find_chip("STM32L151VDT6").revision_map.source.document_id == "ES0240"
    assert real.find_chip("STM32L162ZET6").revision_map.source.document_id == "ES0242"
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32L151RET6")["errata"]
    }
    assert "st-stm32l1e-151e-interrupted-strd-partial-program" in ids
    assert not any(i.startswith("st-stm32l1-") for i in ids)
