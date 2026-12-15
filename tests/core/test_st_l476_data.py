"""Checks on the STM32L476xx/STM32L486xx data from ST ES0250 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0250_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0250.yaml"

pytestmark = pytest.mark.skipif(not ES0250_FILE.is_file(), reason="ES0250 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0250_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0250"]
    assert len(recs) == 132  # rows of ES0250 Rev 13, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("13", "2025-05-26")
    }
    assert all(list(r.part_numbers) == ["STM32L476xx", "STM32L486xx"] for r in recs)
    revs = {r.source.section: list(r.affected_silicon_revisions) for r in recs}
    assert revs["2.2.24"] == ["3"] and revs["2.2.22"] == ["4"]
    assert revs["2.27.2"] == ["3", "4"]


def test_l476_revision_ids(real):
    chip = real.find_chip("STM32L476RG")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("3", "0x1003"),
        ("4", "0x1007"),
    ]
    assert real.find_chip("STM32L486VG").family == "stm32l4"


def test_l476_queries(real):
    check = make_query_tools(real)["check_before_coding"]
    swpmi = check(chip="STM32L476RG", peripheral="swpmi", silicon_revision="4")
    assert swpmi["count"] == 5
    sai = check(chip="STM32L476RG", peripheral="sai", silicon_revision="0x1007")
    assert sai["silicon_revision"] == "4" and sai["count"] == 3
    tsc = check(chip="STM32L476RG", peripheral="tsc", silicon_revision="4")
    assert all(e["peripheral"] == "touch" for e in tsc["errata"])
    assert tsc["count"] >= 1
    rev3 = check(chip="STM32L476RG", peripheral="clock", silicon_revision="3")
    assert "st-stm32l4-476-msi-high-range-stop0-wakeup" in {
        e["id"] for e in rev3["errata"]
    }
