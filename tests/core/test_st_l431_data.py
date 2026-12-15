"""Checks on the STM32L431/432/433/442/443 data from ST ES0318 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0318_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0318.yaml"

pytestmark = pytest.mark.skipif(not ES0318_FILE.is_file(), reason="ES0318 data absent")

PARTS = ["STM32L431xx", "STM32L432xx", "STM32L433xx", "STM32L442xx", "STM32L443xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0318_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0318"]
    assert len(recs) == 86  # rows of ES0318 Rev 11, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("11", "2024-12-06")
    }
    # Every row of Table 3 marks both revisions, so nothing is fixed yet.
    assert all(list(r.affected_silicon_revisions) == ["A", "Z"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32L432KC", "STM32L431CB", "STM32L443VC"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("Z", "0x1001")]
    assert real.resolve_revision(chip, "0x1001").name == "Z"
    assert resolve_revision(real, chip, "A").name == "A"


def test_spi_answer_for_l432(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32L432KC", peripheral="spi", silicon_revision="Z")["errata"]}
    assert "st-stm32l4-431-spi-master-extra-clock-high-sysclk" in ids
    assert "st-stm32l4-431-bsy-unreliable-slave-end" in ids
    # The L476 records stay on their own parts.
    assert not any(i.startswith("st-stm32l4-476-") for i in ids)
