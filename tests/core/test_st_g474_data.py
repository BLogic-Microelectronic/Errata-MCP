"""Checks on the STM32G474xx data from ST ES0430 (data/st/stm32g4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0430_FILE = DATA_DIR / "st" / "stm32g4" / "errata-es0430.yaml"

pytestmark = pytest.mark.skipif(not ES0430_FILE.is_file(), reason="ES0430 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0430_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0430"]
    assert len(recs) == 73  # rows of ES0430 Rev 10, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("10", "2026-11-02")
    }
    assert all(list(r.part_numbers) == ["STM32G474xx"] for r in recs)
    revs = {r.source.section: list(r.affected_silicon_revisions) for r in recs}
    assert (
        revs["2.7.7"] == ["Z"]
        and revs["2.7.10"] == ["Y"]
        and revs["2.9.1"] == ["Z", "Y"]
    )


def test_g4_groups_are_separate(real):
    assert [r.id_value for r in real.find_chip("STM32G474RE").revisions] == [
        "0x2001",
        "0x2002",
        "0x2003",
    ]
    assert list(real.find_chip("STM32G431RB").part_numbers) == ["STM32G431xx"]


def test_hrtim_and_qspi_queries(real):
    check = make_query_tools(real)["check_before_coding"]
    hr = check(chip="STM32G474RE", peripheral="hrtim", silicon_revision="X")
    assert {e["id"] for e in hr["errata"]} >= {
        "st-stm32g4-474-hrtim-burst-restart-from-crest",
        "st-stm32g4-474-hrtim-greater-than-pwm-wrong-level",
    }
    qspi = check(chip="STM32G474RE", peripheral="qspi", silicon_revision="X")
    assert qspi["count"] == 4
    assert (
        check(chip="STM32G431RB", peripheral="qspi", silicon_revision="X")["count"] == 0
    )
