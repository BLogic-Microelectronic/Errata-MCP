"""Checks on the STM32L451/L452/L462 data from ST ES0387 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0387_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0387.yaml"

pytestmark = pytest.mark.skipif(not ES0387_FILE.is_file(), reason="ES0387 data absent")

PARTS = ["STM32L451xx", "STM32L452xx", "STM32L462xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0387_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0387"]
    assert len(recs) == 81  # rows of ES0387 Rev 11, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("11", "2024-12-06")
    }
    # Table 3 has only revision Y.
    assert all(list(r.affected_silicon_revisions) == ["Y"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32L451CC", "STM32L452RE", "STM32L462VE"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Y", "0x2001")]
    assert real.resolve_revision(chip, "0x2001").name == "Y"
    assert resolve_revision(real, chip, "Y").name == "Y"


def test_flash_answer_for_l452(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32L452RE", peripheral="flash", silicon_revision="Y")["errata"]}
    assert "st-stm32l4-451-sram2-to-flash-return-misexecutes" in ids
    assert "st-stm32l4-451-optverr-set-first-lot" in ids
    # The L431, L412 and L476 records stay on their own parts.
    assert not any(i.startswith(("st-stm32l4-431-", "st-stm32l4-412-", "st-stm32l4-476-")) for i in ids)
