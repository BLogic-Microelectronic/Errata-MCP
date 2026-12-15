"""Checks on the STM32H543xx/STM32H553xx data from ST ES0683 (data/st/stm32h5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0683_FILE = DATA_DIR / "st" / "stm32h5" / "errata-es0683.yaml"

pytestmark = pytest.mark.skipif(not ES0683_FILE.is_file(), reason="ES0683 data absent")

PREFIX = "st-stm32h5-543-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0683"]
    return {r.source.section: r for r in recs}


def test_es0683_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0683"]
    assert len(recs) == 45  # rows of ES0683 Rev 1, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.13", "2.2.14"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("1", "2026-06-26")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32H543xx", "STM32H553xx"] for r in recs)


def test_rev_ids(real):
    chip = real.find_chip("STM32H543ZG")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]


def test_single_revision(by_section):
    assert all(list(r.affected_silicon_revisions) == ["A"] for r in by_section.values())


def test_rtc_write_protection_entry(by_section):
    rec = by_section["2.10.3"]
    assert rec.peripheral == "rtc"
    assert rec.workaround.status == "none"
