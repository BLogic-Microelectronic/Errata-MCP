"""Checks on the STM32G050x6/x8 data from ST ES0544 (data/st/stm32g0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0544_FILE = DATA_DIR / "st" / "stm32g0" / "errata-es0544.yaml"

pytestmark = pytest.mark.skipif(not ES0544_FILE.is_file(), reason="ES0544 data absent")

PREFIX = "st-stm32g0-050-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0544"]
    return {r.source.section: r for r in recs}


def test_es0544_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0544"]
    assert len(recs) == 40  # rows of ES0544 Rev 4, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.7", "2.10.3"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2026-10-05")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32G050xx"] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns: Rev. A, Rev. Z, Rev. Y/1.
    assert list(by_section["2.2.8"].affected_silicon_revisions) == ["A"]
    assert by_section["2.2.8"].fixed_in_revision == "Z"
    assert list(by_section["2.2.10"].affected_silicon_revisions) == ["A", "Z"]
    assert by_section["2.2.10"].fixed_in_revision == "Y"
    assert list(by_section["2.11.2"].affected_silicon_revisions) == ["A", "Z", "Y", "1"]
    assert by_section["2.11.2"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32G050C8")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("Z", "0x1001"), ("Y", "0x1003"), ("1", "0x1003")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    first = get_errata(chip="STM32G050C8T6", silicon_revision="0x1000", peripheral="adc")
    assert PREFIX + "offset-out-of-spec-low-vref" in {e["id"] for e in first["errata"]}
    later = get_errata(chip="STM32G050C8T6", silicon_revision="0x1001", peripheral="adc")
    assert PREFIX + "offset-out-of-spec-low-vref" not in {e["id"] for e in later["errata"]}
