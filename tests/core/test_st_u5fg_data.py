"""Checks on the STM32U5Fxxx and STM32U5Gxxx data from ST ES0595 (data/st/stm32u5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0595_FILE = DATA_DIR / "st" / "stm32u5" / "errata-es0595.yaml"

pytestmark = pytest.mark.skipif(not ES0595_FILE.is_file(), reason="ES0595 data absent")

PREFIX = "st-stm32u5-5fg-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0595"]
    return {r.source.section: r for r in recs}


def test_es0595_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0595"]
    assert len(recs) == 74  # rows of ES0595 Rev 4, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.10", "2.7.4"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2026-07-01")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32U5Fxxx", "STM32U5Gxxx"] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns: Rev. Z only.
    assert list(by_section["2.7.1"].affected_silicon_revisions) == ["Z"]
    assert by_section["2.7.1"].fixed_in_revision is None
    assert list(by_section["2.4.6"].affected_silicon_revisions) == ["Z"]
    assert by_section["2.4.6"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32U5G9ZJ")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    first = get_errata(chip="STM32U5G9ZJT6", silicon_revision="0x1001", peripheral="qspi")
    assert PREFIX + "octospi-skipped-bytes-four-byte-boundary" in {e["id"] for e in first["errata"]}


def test_octospi_and_hspi_sections_stay_apart(by_section):
    # 2.4 is OCTOSPI and 2.5 is HSPI; the same text appears in both.
    assert "HSPI" not in by_section["2.4.10"].title
    assert "HSPI" in by_section["2.5.9"].title
    assert by_section["2.4.10"].id != by_section["2.5.9"].id


def test_skipped_bytes_entry_has_steps(by_section):
    rec = by_section["2.4.6"]
    assert rec.peripheral == "qspi"
    assert rec.workaround.status == "available"
    assert rec.workaround.steps
