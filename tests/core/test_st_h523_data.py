"""Checks on the STM32H523xx/STM32H533xx data from ST ES0621 (data/st/stm32h5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0621_FILE = DATA_DIR / "st" / "stm32h5" / "errata-es0621.yaml"

pytestmark = pytest.mark.skipif(not ES0621_FILE.is_file(), reason="ES0621 data absent")

PREFIX = "st-stm32h5-523-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0621"]
    return {r.source.section: r for r in recs}


def test_es0621_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0621"]
    assert len(recs) == 84  # rows of ES0621 Rev 3, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.4.13"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("3", "2026-01-05")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32H523xx", "STM32H533xx"] for r in recs)


def test_rev_ids(real):
    chip = real.find_chip("STM32H533RE")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]


def test_single_revision(by_section):
    assert all(list(r.affected_silicon_revisions) == ["A"] for r in by_section.values())
    assert all(r.fixed_in_revision is None for r in by_section.values())


def test_i3c_target_entry(by_section):
    rec = by_section["2.14.5"]
    assert rec.peripheral == "i3c"
    assert rec.workaround.steps
