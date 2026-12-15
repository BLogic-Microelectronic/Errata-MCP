"""Checks on the STM32L151/L152x6/8/B-A data from ST ES0224 Rev 10 (data/st/stm32l1a)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0224_FILE = DATA_DIR / "st" / "stm32l1a" / "errata-es0224.yaml"

pytestmark = pytest.mark.skipif(not ES0224_FILE.is_file(), reason="ES0224 data absent")

PARTS = [
    "STM32L151x6-A",
    "STM32L151x8-A",
    "STM32L151xB-A",
    "STM32L152x6-A",
    "STM32L152x8-A",
    "STM32L152xB-A",
]
DOC_ERRATA = {"2.4.2", "2.6.2", "2.11.7", "2.12.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0224"]


def test_es0224_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 59
    assert not DOC_ERRATA & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("10", "2024-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l1a-151-")
        assert r.family == "stm32l1a"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields


def test_fixed_in_rev_1(real):
    fixed = {r.source.section: r for r in _recs(real) if r.fixed_in_revision}
    assert set(fixed) == {"2.2.1", "2.2.3"}
    for r in fixed.values():
        assert list(r.affected_silicon_revisions) == ["A", "Z"]
        assert r.fixed_in_revision == "1"


def test_chip_and_revision(real):
    chip = real.find_chip("STM32L151CB-A")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("A", "0x1000"),
        ("Z", "0x1018"),
        ("1", "0x1038"),
        ("Y", "0x1038"),
    ]
    tools = make_core_tools(real)
    old = {
        e["id"]
        for e in tools["get_errata"](chip="STM32L152RB-A", silicon_revision="Z")[
            "errata"
        ]
    }
    new = {
        e["id"]
        for e in tools["get_errata"](chip="STM32L152RB-A", silicon_revision="Y")[
            "errata"
        ]
    }
    assert "st-stm32l1a-151-flash-wakeup-power-down" in old - new
    assert "st-stm32l1a-151-backup-registers-20-bytes" in old & new
