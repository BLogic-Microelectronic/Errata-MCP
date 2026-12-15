"""Checks on the STM32L4P5/L4Q5 data from ST ES0510 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0510_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0510.yaml"

pytestmark = pytest.mark.skipif(not ES0510_FILE.is_file(), reason="ES0510 data absent")

PARTS = ["STM32L4P5xx", "STM32L4Q5xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0510_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0510"]
    assert len(recs) == 71  # rows of ES0510 Rev 4, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2023-05-09")
    }
    # Table 3 has only revision Z.
    assert all(list(r.affected_silicon_revisions) == ["Z"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32L4P5ZG", "STM32L4P5CE", "STM32L4Q5AG"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001")]
    assert real.resolve_revision(chip, "0x1001").name == "Z"
    assert resolve_revision(real, chip, "Z").name == "Z"


def test_octospi_answer_for_l4p5(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32L4P5ZG", peripheral="qspi", silicon_revision="Z")["errata"]}
    assert "st-stm32l4-4p5-octospi-and-match-full-mask-spurious-irq" in ids
    assert "st-stm32l4-4p5-octospi-dqs-input-octal-only" in ids
    # The L4R/L4S, L431 and L476 records stay on their own parts.
    assert not any(i.startswith(("st-stm32l4-431-", "st-stm32l4-4r5-", "st-stm32l4-476-")) for i in ids)
