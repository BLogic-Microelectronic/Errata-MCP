"""Checks on the STM32G031x4/x6/x8 data from ST ES0487 (data/st/stm32g0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0487_FILE = DATA_DIR / "st" / "stm32g0" / "errata-es0487.yaml"

pytestmark = pytest.mark.skipif(not ES0487_FILE.is_file(), reason="ES0487 data absent")

PREFIX = "st-stm32g0-031-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0487"]
    return {r.source.section: r for r in recs}


def test_es0487_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0487"]
    assert len(recs) == 46  # rows of ES0487 Rev 7, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.10", "2.5.6", "2.9.4", "2.10.3"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2026-09-29")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32G031xx"] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns group markings: Z/3, Y/4, X/6/5.
    assert list(by_section["2.2.3"].affected_silicon_revisions) == ["Z", "3"]
    assert by_section["2.2.3"].fixed_in_revision == "Y"
    assert list(by_section["2.2.12"].affected_silicon_revisions) == ["Z", "3", "Y", "4"]
    assert by_section["2.2.12"].fixed_in_revision == "X"
    assert list(by_section["2.9.1"].affected_silicon_revisions) == [
        "Z", "3", "Y", "4", "X", "5", "6"
    ]
    assert by_section["2.9.1"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32G031K8")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("Z", "0x1001"),
        ("3", "0x1001"),
        ("Y", "0x1003"),
        ("4", "0x1003"),
        ("X", "0x1007"),
        ("5", "0x1007"),
        ("6", "0x1007"),
    ]


def test_query_by_marking(real):
    get_errata = make_core_tools(real)["get_errata"]
    rev_3 = get_errata(chip="STM32G031K8T6", silicon_revision="3", peripheral="flash")
    assert PREFIX + "rdp1-boot0-pin-flash-boot" in {e["id"] for e in rev_3["errata"]}
    rev_4 = get_errata(chip="STM32G031K8T6", silicon_revision="4", peripheral="flash")
    assert PREFIX + "rdp1-boot0-pin-flash-boot" not in {e["id"] for e in rev_4["errata"]}
