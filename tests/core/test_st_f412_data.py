"""Checks on the STM32F412xE/xG data from ST ES0305 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0305_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0305.yaml"

pytestmark = pytest.mark.skipif(not ES0305_FILE.is_file(), reason="ES0305 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0305_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0305"]
    assert len(recs) == 72  # limitations in ES0305 Rev 15, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata (Table 4) get no record.
    assert not {"2.8.2", "2.12.6", "2.12.10"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("15", "2025-02-14")
    }
    by_sec = {r.source.section: r for r in recs}
    # The one revision-specific row of Table 3.
    assert list(by_sec["2.2.13"].affected_silicon_revisions) == ["Z"]
    assert by_sec["2.2.13"].fixed_in_revision == "B"
    others = [r for r in recs if r.source.section != "2.2.13"]
    assert all(list(r.affected_silicon_revisions) == ["Z", "B", "1", "C"] for r in others)
    assert all(r.fixed_in_revision is None for r in others)
    assert all(list(r.part_numbers) == ["STM32F412xE", "STM32F412xG"] for r in recs)


def test_rev_ids(real):
    chip = real.find_chip("STM32F412ZG")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("Z", "0x1001"),
        ("B", "0x2000"),
        ("1", "0x3000"),
        ("C", "0x3000"),
    ]
    assert resolve_revision(real, chip, "0x2000").name == "B"
    # 1 and C share REV_ID 0x3000, so the value alone is ambiguous.
    assert real.resolve_revision(chip, "0x3000") is None
    assert resolve_revision(real, chip, "C").name == "C"


def test_f412_flash_erase_only_on_z(real):
    check = make_query_tools(real)["check_before_coding"]
    z = {e["id"] for e in check(chip="STM32F412RG", peripheral="flash", silicon_revision="Z")["errata"]}
    b = {e["id"] for e in check(chip="STM32F412RG", peripheral="flash", silicon_revision="B")["errata"]}
    assert "st-stm32f4-412-flash-sector-erase-sectors-5-11" in z
    assert "st-stm32f4-412-flash-sector-erase-sectors-5-11" not in b
    assert all(i.startswith("st-stm32f4-412-") for i in z)
