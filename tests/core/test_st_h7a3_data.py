"""Checks on the STM32H7A3/H7B3/H7B0 data from ST ES0478 (data/st/stm32h7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0478_FILE = DATA_DIR / "st" / "stm32h7" / "errata-es0478.yaml"

pytestmark = pytest.mark.skipif(not ES0478_FILE.is_file(), reason="ES0478 data absent")

PARTS = ["STM32H7A3xI", "STM32H7A3xG", "STM32H7B0xB", "STM32H7B3xI"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0478_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0478"]
    assert len(recs) == 63  # rows of ES0478 Rev 12, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("12", "2025-07-03")
    }
    assert all(list(r.part_numbers) == PARTS for r in recs)
    by_section = {r.source.section: r for r in recs}
    # 2.2.1 is marked for revision Z only, so X fixes it.
    assert list(by_section["2.2.1"].affected_silicon_revisions) == ["Z"]
    assert by_section["2.2.1"].fixed_in_revision == "X"
    others = [r for s, r in by_section.items() if s != "2.2.1"]
    assert all(list(r.affected_silicon_revisions) == ["Z", "X"] for r in others)
    assert all(r.fixed_in_revision is None for r in others)


@pytest.mark.parametrize("chip_name", ["STM32H7A3ZI", "STM32H7A3VG", "STM32H7B0VB", "STM32H7B3LI"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001"), ("X", "0x1007")]
    assert real.resolve_revision(chip, "0x1007").name == "X"
    assert resolve_revision(real, chip, "Z").name == "Z"


def test_flash_answer_for_h7b3(real):
    check = make_query_tools(real)["check_before_coding"]
    rev_z = {e["id"] for e in check(chip="STM32H7B3ZI", peripheral="flash", silicon_revision="Z")["errata"]}
    rev_x = {e["id"] for e in check(chip="STM32H7B3ZI", peripheral="flash", silicon_revision="X")["errata"]}
    assert "st-stm32h7-7a3-system-reset-during-flash-op-stalls" in rev_z
    assert "st-stm32h7-7a3-system-reset-during-flash-op-stalls" not in rev_x
    # Records of other STM32H7 lines stay on their own parts.
    assert not any(i.startswith(("st-stm32h7-743-", "st-stm32h7-723-")) for i in rev_z | rev_x)
