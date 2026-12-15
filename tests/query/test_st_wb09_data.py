"""Checks on the STM32WB09xE data from ST ES0584 Rev 3 (data/st/stm32wb0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0584_FILE = DATA_DIR / "st" / "stm32wb0" / "errata-es0584.yaml"

pytestmark = pytest.mark.skipif(not ES0584_FILE.is_file(), reason="ES0584 data absent")

PARTS = ["STM32WB09KE", "STM32WB09TE"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0584_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0584"]
    assert sorted(r.source.section for r in recs) == [
        "2.2.1",
        "2.3.1",
        "2.4.1",
        "2.5.1",
        "2.5.2",
    ]
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("3", "2026-08-10")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wb0-09-")
        assert r.family == "stm32wb0"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_chip_and_revision(real):
    chip = real.find_chip("STM32WB09KE")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x0110")]
    rmap = next(m for m in real.revision_maps if "STM32WB09KE" in m.part_numbers)
    assert list(rmap.unverified_fields) == ["revisions"]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32WB09TE", silicon_revision="Z")["errata"]
    assert "st-stm32wb0-09-rtc-interrupt-lost-run-mode" in {e["id"] for e in out}
