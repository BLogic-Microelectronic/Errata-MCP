"""Checks on the STM32L496/L4A6 data from ST ES0335 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0335_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0335.yaml"

pytestmark = pytest.mark.skipif(not ES0335_FILE.is_file(), reason="ES0335 data absent")

PARTS = ["STM32L496xx", "STM32L4A6xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0335_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0335"]
    assert len(recs) == 86  # rows of ES0335 Rev 19, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("19", "2024-12-09")
    }
    # Table 3 has only revision B.
    assert all(list(r.affected_silicon_revisions) == ["B"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32L496ZG", "STM32L496RE", "STM32L4A6VG"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("B", "0x2000")]
    assert real.resolve_revision(chip, "0x2000").name == "B"
    assert resolve_revision(real, chip, "B").name == "B"


def test_flash_answer_for_l496(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32L496ZG", peripheral="flash", silicon_revision="B")["errata"]}
    assert "st-stm32l4-496-dual-bank-boot-fails-boot0-pin" in ids
    assert "st-stm32l4-496-dual-bank-boot-fails-aliased-sram2-sp" in ids
    # The other L4 records stay on their own parts.
    assert not any(i.startswith(("st-stm32l4-431-", "st-stm32l4-412-", "st-stm32l4-451-", "st-stm32l4-476-")) for i in ids)
