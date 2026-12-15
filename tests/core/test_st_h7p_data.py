"""Checks on the STM32H7P4/H7P5 data from ST ES0678 (data/st/stm32h7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0678_FILE = DATA_DIR / "st" / "stm32h7" / "errata-es0678.yaml"

pytestmark = pytest.mark.skipif(not ES0678_FILE.is_file(), reason="ES0678 data absent")

PARTS = ["STM32H7P4xx", "STM32H7P5xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0678_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0678"]
    assert len(recs) == 35  # rows of ES0678 Rev 1, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {("1", "2026-10-23")}
    assert all(list(r.affected_silicon_revisions) == ["Z"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32H7P4VG", "STM32H7P5II"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001")]
    assert real.resolve_revision(chip, "0x1001").name == "Z"
    assert resolve_revision(real, chip, "Z").name == "Z"


def test_timer_answer_for_h7p5(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32H7P5ZI", peripheral="timer", silicon_revision="Z")["errata"]}
    assert "st-stm32h7-7p4-hrtim-deadtime-insertion-mode-not-functional" in ids
    assert "st-stm32h7-7p4-hrtim-delayed-idle-deadtime" in ids
    assert not any(i.startswith("st-stm32h7-743-") for i in ids)
