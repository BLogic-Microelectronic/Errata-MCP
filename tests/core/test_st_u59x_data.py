"""Checks on the STM32U59xxx/STM32U5Axxx data from ST ES0553 (data/st/stm32u5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0553_FILE = DATA_DIR / "st" / "stm32u5" / "errata-es0553.yaml"

pytestmark = pytest.mark.skipif(not ES0553_FILE.is_file(), reason="ES0553 data absent")

PREFIX = "st-stm32u5-59x-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0553"]
    return {r.source.section: r for r in recs}


def test_es0553_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0553"]
    assert len(recs) == 78  # rows of ES0553 Rev 6, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.11", "2.8.4"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2026-06-30")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32U595xx", "STM32U599xx", "STM32U5A5xx", "STM32U5A9xx"] for r in recs)


def test_rev_ids(real):
    chip = real.find_chip("STM32U5A9NJ")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("X", "0x3001"), ("W", "0x3003")]


def test_revision_columns(by_section):
    # Table 3 columns: Rev. X, Rev. W.
    assert list(by_section["2.2.10"].affected_silicon_revisions) == ["X"]
    assert by_section["2.2.10"].fixed_in_revision == "W"
    assert list(by_section["2.16.1"].affected_silicon_revisions) == ["X", "W"]
    assert by_section["2.16.1"].fixed_in_revision is None


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    rev_x = get_errata(chip="STM32U5A9NJH6Q", silicon_revision="0x3001", peripheral="power")
    assert PREFIX + "lockup-reset-in-stop2-ram-off" in {e["id"] for e in rev_x["errata"]}
    rev_w = get_errata(chip="STM32U5A9NJH6Q", silicon_revision="0x3003", peripheral="power")
    assert PREFIX + "lockup-reset-in-stop2-ram-off" not in {e["id"] for e in rev_w["errata"]}


def test_hspi_entries_are_tagged(by_section):
    hspi = [by_section[s] for s in ("2.6.2", "2.6.3", "2.6.6")]
    assert all(r.peripheral == "qspi" and "hspi" in r.tags for r in hspi)
