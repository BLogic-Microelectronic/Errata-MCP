"""Checks on the STM32F070x6/xB data from ST ES0291 (data/st/stm32f0).

ES0291 Table 3 has one status column per part group (x6: A/1, xB: Y/1/2).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0291_FILE = DATA_DIR / "st" / "stm32f0" / "errata-es0291.yaml"

pytestmark = pytest.mark.skipif(not ES0291_FILE.is_file(), reason="ES0291 data absent")

PREFIX = "st-stm32f0-070-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0291"]
    return {r.source.section: r for r in recs}


def test_es0291_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0291"]
    assert len(recs) == 45  # rows of ES0291 Rev 4, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    assert not {"2.4.2", "2.6.2", "2.9.4", "2.11.4", "2.12.1"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2020-12-03")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)


def test_part_group_columns(by_section):
    for sec in ("2.9.1", "2.9.2", "2.10.1"):
        assert list(by_section[sec].part_numbers) == ["STM32F070xB"], sec
        assert set(by_section[sec].affected_silicon_revisions) == {"Y", "1", "2"}, sec
    both = by_section["2.11.1"]
    assert list(both.part_numbers) == ["STM32F070x6", "STM32F070xB"]
    assert set(both.affected_silicon_revisions) == {"A", "1", "Y", "2"}


def test_rev_ids(real):
    assert [(r.name, r.id_value) for r in real.find_chip("STM32F070F6").revisions] == [
        ("A", "0x1000"), ("1", "0x1000")
    ]
    assert [(r.name, r.id_value) for r in real.find_chip("STM32F070RB").revisions] == [
        ("Y", "0x2001"), ("1", "0x2001"), ("2", "0x2001")
    ]


def test_usart4_erratum_is_xb_only(real):
    get_errata = make_core_tools(real)["get_errata"]
    rid = PREFIX + "usart4-pc11-no-output"
    assert rid in {e["id"] for e in get_errata(chip="STM32F070RBT6", peripheral="usart")["errata"]}
    assert rid not in {e["id"] for e in get_errata(chip="STM32F070F6P6", peripheral="usart")["errata"]}
