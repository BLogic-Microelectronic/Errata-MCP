"""Checks on the STM32U031x4/6/8 data from ST ES0603 Rev 2 (data/st/stm32u0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0603_FILE = DATA_DIR / "st" / "stm32u0" / "errata-es0603.yaml"

pytestmark = pytest.mark.skipif(not ES0603_FILE.is_file(), reason="ES0603 data absent")

PARTS = ["STM32U031x4", "STM32U031x6", "STM32U031x8"]
SECTIONS = (
    ["2.1.1", "2.2.1", "2.3.1", "2.4.1", "2.4.2", "2.5.1", "2.5.2", "2.5.3"]
    + ["2.6.1", "2.6.2", "2.6.3", "2.7.1", "2.8.1", "2.8.2"]
    + ["2.9.1", "2.9.2", "2.9.3", "2.9.4", "2.10.1", "2.11.1", "2.11.2"]
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0603_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0603"]
    assert sorted(r.source.section for r in recs) == sorted(SECTIONS)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("2", "2024-02-13")
    }
    for r in recs:
        assert r.id.startswith("st-stm32u0-031-")
        assert r.family == "stm32u0"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_no_usb_items(real):
    # ES0602's USB sections (2.12.x) are not in ES0603.
    recs = [r for r in real.records if r.source.document_id == "ES0603"]
    assert not [r for r in recs if r.source.section.startswith("2.12.")]


def test_chip_and_revision(real):
    chip = real.find_chip("STM32U031x8")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32U031R8", silicon_revision="A")["errata"]
    assert "st-stm32u0-031-pc13-disturbs-lse" in {e["id"] for e in out}
