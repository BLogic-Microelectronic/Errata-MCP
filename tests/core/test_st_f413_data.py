"""Checks on the STM32F413xG/xH and STM32F423xH data from ST ES0372 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0372_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0372.yaml"

pytestmark = pytest.mark.skipif(not ES0372_FILE.is_file(), reason="ES0372 data absent")

PARTS = ["STM32F413xG", "STM32F413xH", "STM32F423xH"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0372_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0372"]
    assert len(recs) == 71  # limitations in ES0372 Rev 8, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Table 4 rows, and 2.2.13, which neither table lists, have no record.
    assert not {"2.8.2", "2.12.6", "2.12.10", "2.2.13"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("8", "2026-04-08")
    }
    assert all(list(r.affected_silicon_revisions) == ["A", "1"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == PARTS for r in recs)


@pytest.mark.parametrize("chip_name", ["STM32F413ZH", "STM32F413CG", "STM32F423VH"])
def test_shared_rev_id(real, chip_name):
    chip = real.find_chip(chip_name)
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("1", "0x1000")]
    assert real.resolve_revision(chip, "0x1000") is None
    assert resolve_revision(real, chip, "1").name == "1"


def test_f413_spi_answer(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32F413ZH", peripheral="spi", silicon_revision="1")["errata"]}
    assert "st-stm32f4-413-spi-crc-frozen-dma-full-duplex" in ids
    assert all(i.startswith("st-stm32f4-413-") for i in ids)
