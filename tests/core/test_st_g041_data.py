"""Checks on the STM32G041x6/x8 data from ST ES0488 (data/st/stm32g0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0488_FILE = DATA_DIR / "st" / "stm32g0" / "errata-es0488.yaml"

pytestmark = pytest.mark.skipif(not ES0488_FILE.is_file(), reason="ES0488 data absent")

PREFIX = "st-stm32g0-041-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0488"]
    return {r.source.section: r for r in recs}


def test_es0488_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0488"]
    assert len(recs) == 46  # rows of ES0488 Rev 7, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.10", "2.5.6", "2.6.1", "2.10.4", "2.11.3"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2026-10-01")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32G041xx"] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns: Rev. Z/3, Rev. Y/4, Rev. X/6/5.
    assert list(by_section["2.2.4"].affected_silicon_revisions) == ["Z", "3"]
    assert by_section["2.2.4"].fixed_in_revision == "Y"
    assert list(by_section["2.2.13"].affected_silicon_revisions) == ["Z", "3", "Y", "4"]
    assert by_section["2.2.13"].fixed_in_revision == "X"
    assert list(by_section["2.11.4"].affected_silicon_revisions) == ["Z", "3", "Y", "4", "X", "5", "6"]
    assert by_section["2.11.4"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32G041K8")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001"), ("3", "0x1001"), ("Y", "0x1003"), ("4", "0x1003"), ("X", "0x1007"), ("5", "0x1007"), ("6", "0x1007")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    first = get_errata(chip="STM32G041K8T6", silicon_revision="0x1001", peripheral="dma")
    assert PREFIX + "dmamux-exti-sync-trigger" in {e["id"] for e in first["errata"]}
    later = get_errata(chip="STM32G041K8T6", silicon_revision="0x1003", peripheral="dma")
    assert PREFIX + "dmamux-exti-sync-trigger" not in {e["id"] for e in later["errata"]}
