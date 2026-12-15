"""Checks on the STM32F030x4/x6/x8/xC data from ST ES0219 (data/st/stm32f0).

ES0219 Table 3 has one status column per part group, and the same marking
letter maps to a different REV_ID in each group, so the data uses one
revision map per group and records list the parts of the columns they mark.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0219_FILE = DATA_DIR / "st" / "stm32f0" / "errata-es0219.yaml"

pytestmark = pytest.mark.skipif(not ES0219_FILE.is_file(), reason="ES0219 data absent")

PREFIX = "st-stm32f0-030-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0219"]
    return {r.source.section: r for r in recs}


def test_es0219_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0219"]
    assert len(recs) == 47  # rows of ES0219 Rev 6, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata (Table 4) are not limitations and have no record.
    assert not {"2.3.2", "2.5.2", "2.8.4", "2.10.6"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2024-03-27")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    # A column per part group gives no single "fixed in" revision.
    assert all(r.fixed_in_revision is None for r in recs)


def test_part_group_columns(by_section):
    # 2.2.1 is marked for the x4 and x8 columns only.
    rec = by_section["2.2.1"]
    assert list(rec.part_numbers) == ["STM32F030x4", "STM32F030x8"]
    assert set(rec.affected_silicon_revisions) == {"A", "1", "2", "B"}
    # 2.11.1 (bxCAN) is marked for the x4 column only.
    assert list(by_section["2.11.1"].part_numbers) == ["STM32F030x4"]
    assert set(by_section["2.11.1"].affected_silicon_revisions) == {"A", "1", "2"}
    # 2.9.6 is marked for the xC column only.
    assert list(by_section["2.9.6"].part_numbers) == ["STM32F030xC"]
    assert set(by_section["2.9.6"].affected_silicon_revisions) == {"A", "1"}


def test_rev_ids(real):
    assert [(r.name, r.id_value) for r in real.find_chip("STM32F030F4").revisions] == [
        ("A", "0x1000"), ("1", "0x1000"), ("2", "0x1000")
    ]
    assert [(r.name, r.id_value) for r in real.find_chip("STM32F030C8").revisions] == [
        ("B", "0x2000"), ("1", "0x2000"), ("2", "0x2000")
    ]
    assert [(r.name, r.id_value) for r in real.find_chip("STM32F030RC").revisions] == [
        ("A", "0x1000"), ("1", "0x1000")
    ]


def test_query_respects_part_groups(real):
    get_errata = make_core_tools(real)["get_errata"]
    can_id = PREFIX + "can-ttcm-not-supported"
    small = get_errata(chip="STM32F030F4P6", peripheral="can")
    assert can_id in {e["id"] for e in small["errata"]}
    big = get_errata(chip="STM32F030C8T6", peripheral="can")
    assert can_id not in {e["id"] for e in big["errata"]}
