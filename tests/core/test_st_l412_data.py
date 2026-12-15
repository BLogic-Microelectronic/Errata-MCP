"""Checks on the STM32L412/L422 data from ST ES0456 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0456_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0456.yaml"

pytestmark = pytest.mark.skipif(not ES0456_FILE.is_file(), reason="ES0456 data absent")

PARTS = ["STM32L412xx", "STM32L422xB"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0456_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0456"]
    assert len(recs) == 71  # rows of ES0456 Rev 6, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2024-11-22")
    }
    # Table 3 has only revision A.
    assert all(list(r.affected_silicon_revisions) == ["A"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32L412KB", "STM32L412C8", "STM32L422CB"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]
    assert real.resolve_revision(chip, "0x1000").name == "A"
    assert resolve_revision(real, chip, "A").name == "A"


def test_rtc_answer_for_l412(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32L412KB", peripheral="rtc", silicon_revision="A")["errata"]}
    assert "st-stm32l4-412-rtc-config-ignored-short-run" in ids
    assert "st-stm32l4-412-lpcal-changes-calibration-formula" in ids
    # The L431 and L476 records stay on their own parts.
    assert not any(i.startswith(("st-stm32l4-431-", "st-stm32l4-476-")) for i in ids)
