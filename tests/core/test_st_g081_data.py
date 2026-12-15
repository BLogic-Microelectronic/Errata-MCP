"""Checks on the STM32G081xB data from ST ES0412 (data/st/stm32g0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0412_FILE = DATA_DIR / "st" / "stm32g0" / "errata-es0412.yaml"

pytestmark = pytest.mark.skipif(not ES0412_FILE.is_file(), reason="ES0412 data absent")

PREFIX = "st-stm32g0-081-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0412"]
    return {r.source.section: r for r in recs}


def test_es0412_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0412"]
    assert len(recs) == 54  # rows of ES0412 Rev 6, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.10", "2.6.6", "2.8.1", "2.12.4", "2.13.3"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2026-09-29")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32G081xx"] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns: Rev. B, Rev. Y/1/2, Rev. X/3.
    assert list(by_section["2.2.4"].affected_silicon_revisions) == ["B"]
    assert by_section["2.2.4"].fixed_in_revision == "Y"
    assert list(by_section["2.2.13"].affected_silicon_revisions) == ["B", "Y", "1", "2"]
    assert by_section["2.2.13"].fixed_in_revision == "X"
    assert list(by_section["2.13.4"].affected_silicon_revisions) == ["B", "Y", "1", "2", "X", "3"]
    assert by_section["2.13.4"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32G081RB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("B", "0x2000"), ("Y", "0x2001"), ("1", "0x2001"), ("2", "0x2001"), ("X", "0x2003"), ("3", "0x2003")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    first = get_errata(chip="STM32G081RBT6", silicon_revision="0x2000", peripheral="dma")
    assert PREFIX + "dmamux-exti-sync-trigger" in {e["id"] for e in first["errata"]}
    later = get_errata(chip="STM32G081RBT6", silicon_revision="0x2001", peripheral="dma")
    assert PREFIX + "dmamux-exti-sync-trigger" not in {e["id"] for e in later["errata"]}
