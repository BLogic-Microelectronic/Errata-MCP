"""Checks on the STM32H503CB/EB/KB/RB data from ST ES0561 (data/st/stm32h5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0561_FILE = DATA_DIR / "st" / "stm32h5" / "errata-es0561.yaml"

pytestmark = pytest.mark.skipif(not ES0561_FILE.is_file(), reason="ES0561 data absent")

PREFIX = "st-stm32h5-503-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0561"]
    return {r.source.section: r for r in recs}


def test_es0561_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0561"]
    assert len(recs) == 57  # rows of ES0561 Rev 6, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.15", "2.2.18", "2.2.20"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2026-04-03")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32H503xB"] for r in recs)


def test_revision_columns(by_section):
    assert list(by_section["2.2.3"].affected_silicon_revisions) == ["A"]
    assert by_section["2.2.3"].fixed_in_revision == "Z"
    assert list(by_section["2.2.6"].affected_silicon_revisions) == ["A", "Z"]
    assert by_section["2.2.6"].fixed_in_revision == "Y"
    assert list(by_section["2.11.1"].affected_silicon_revisions) == ["Z", "Y"]
    assert by_section["2.11.1"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32H503RB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("A", "0x1000"),
        ("Z", "0x1001"),
        ("Y", "0x1002"),
    ]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    by_id = get_errata(chip="STM32H503CBT6", silicon_revision="0x1001", peripheral="flash")
    by_name = get_errata(chip="STM32H503CBT6", silicon_revision="Z", peripheral="flash")
    ids = {e["id"] for e in by_id["errata"]}
    assert ids == {e["id"] for e in by_name["errata"]}
    assert PREFIX + "flash-read-fails-vos1-vos2" in ids
    rev_y = get_errata(chip="STM32H503CBT6", silicon_revision="Y", peripheral="flash")
    assert PREFIX + "flash-read-fails-vos1-vos2" not in {e["id"] for e in rev_y["errata"]}
