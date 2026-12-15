"""Checks on the STM32WL3RK8/RKB data from ST ES0660 Rev 4 (data/st/stm32wl3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0660_FILE = DATA_DIR / "st" / "stm32wl3" / "errata-es0660.yaml"

pytestmark = pytest.mark.skipif(not ES0660_FILE.is_file(), reason="ES0660 data absent")

PARTS = ["STM32WL3RK8", "STM32WL3RKB"]
SECTIONS = [
    "2.2.1",
    *(f"2.3.{i}" for i in range(1, 9)),
    "2.4.1",
    "2.5.1",
    "2.5.2",
    *(f"2.6.{i}" for i in range(1, 6)),
    *(f"2.7.{i}" for i in range(1, 5)),
    *(f"2.8.{i}" for i in range(1, 7)),
    *(f"2.9.{i}" for i in range(2, 6)),
    "2.10.1",
    "2.11.1",
    "2.11.2",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0660_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0660"]
    assert sorted(r.source.section for r in recs) == sorted(SECTIONS)
    # Documentation errata have no record.
    assert not {"2.5.3", "2.9.1"} & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2026-11-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wl3-rk-")
        assert r.family == "stm32wl3"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["C"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields
    radio = [r for r in recs if r.source.section.startswith("2.3.")]
    assert {r.peripheral for r in radio} == {"radio"}


def test_chip_and_revision(real):
    chip = real.find_chip("STM32WL3RKB")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("C", "0x0123")]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32WL3RK8", silicon_revision="C")["errata"]
    assert "st-stm32wl3-rk-subg-cmos-divider-stuck-pll" in {e["id"] for e in out}
