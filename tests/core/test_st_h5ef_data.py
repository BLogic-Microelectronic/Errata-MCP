"""Checks on the STM32H5Exxx and STM32H5Fxxx data from ST ES0639 (data/st/stm32h5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0639_FILE = DATA_DIR / "st" / "stm32h5" / "errata-es0639.yaml"

pytestmark = pytest.mark.skipif(not ES0639_FILE.is_file(), reason="ES0639 data absent")

PREFIX = "st-stm32h5-5ef-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0639"]
    return {r.source.section: r for r in recs}


def test_es0639_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0639"]
    assert len(recs) == 51  # rows of ES0639 Rev 1, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.3.3"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("1", "2026-02-19")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32H5Exxx", "STM32H5Fxxx"] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns: Rev. A, Rev. Z.
    assert list(by_section["2.2.11"].affected_silicon_revisions) == ["A"]
    assert by_section["2.2.11"].fixed_in_revision == "Z"
    assert list(by_section["2.6.4"].affected_silicon_revisions) == ["A", "Z"]
    assert by_section["2.6.4"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32H5F5LJ")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("Z", "0x1001")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    first = get_errata(chip="STM32H5F5LJH6", silicon_revision="0x1000", peripheral="power")
    assert PREFIX + "vddcore-above-spec" in {e["id"] for e in first["errata"]}
    later = get_errata(chip="STM32H5F5LJH6", silicon_revision="0x1001", peripheral="power")
    assert PREFIX + "vddcore-above-spec" not in {e["id"] for e in later["errata"]}


def test_restated_entries(by_section):
    # Reused text that differs on this sheet is restated, not copied.
    assert "240" in by_section["2.2.10"].description_summary
    assert "revision" not in by_section["2.2.2"].description_summary.lower()
    assert "FDCAN3" in by_section["2.2.13"].description_summary
