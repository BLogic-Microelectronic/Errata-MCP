"""Checks on the STM32G070CB/KB/RB data from ST ES0468 (data/st/stm32g0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0468_FILE = DATA_DIR / "st" / "stm32g0" / "errata-es0468.yaml"

pytestmark = pytest.mark.skipif(not ES0468_FILE.is_file(), reason="ES0468 data absent")

PREFIX = "st-stm32g0-070-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0468"]
    return {r.source.section: r for r in recs}


def test_es0468_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0468"]
    assert len(recs) == 41  # rows of ES0468 Rev 6, Table 2
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.9", "2.5.6", "2.8.4", "2.9.3"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2026-09-29")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32G070xx"] for r in recs)


def test_revision_columns(by_section):
    # Table 2 columns: Rev. B, Rev. Y/1/2, Rev. X/3.
    assert list(by_section["2.2.3"].affected_silicon_revisions) == ["B"]
    assert by_section["2.2.3"].fixed_in_revision == "Y"
    assert list(by_section["2.2.11"].affected_silicon_revisions) == ["B", "Y", "1", "2"]
    assert by_section["2.2.11"].fixed_in_revision == "X"
    assert list(by_section["2.2.10"].affected_silicon_revisions) == ["B", "Y", "1", "2", "X", "3"]
    assert by_section["2.2.10"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32G070RB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("B", "0x2000"), ("Y", "0x2001"), ("1", "0x2001"), ("2", "0x2001"), ("X", "0x2003"), ("3", "0x2003")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    first = get_errata(chip="STM32G070RBT6", silicon_revision="0x2000", peripheral="flash")
    assert PREFIX + "rdp1-boot0-pin-flash-boot" in {e["id"] for e in first["errata"]}
    later = get_errata(chip="STM32G070RBT6", silicon_revision="0x2001", peripheral="flash")
    assert PREFIX + "rdp1-boot0-pin-flash-boot" not in {e["id"] for e in later["errata"]}


def test_rtc_domain_entry_has_steps(by_section):
    rec = by_section["2.2.10"]
    assert rec.peripheral == "rtc"
    assert rec.workaround.steps
