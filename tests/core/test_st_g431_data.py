"""Checks on the STM32G431xx data from ST ES0431 (data/st/stm32g4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0431_FILE = DATA_DIR / "st" / "stm32g4" / "errata-es0431.yaml"

pytestmark = pytest.mark.skipif(not ES0431_FILE.is_file(), reason="ES0431 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0431_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0431"]
    assert len(recs) == 62  # rows of ES0431 Rev 10, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("10", "2026-11-02")
    }
    revs = {r.source.section: list(r.affected_silicon_revisions) for r in recs}
    assert revs["2.2.4"] == ["Z"] and revs["2.5.7"] == ["Z"] and revs["2.5.8"] == ["Z"]
    assert revs["2.5.10"] == ["Y"] and revs["2.6.1"] == ["Z", "Y"]
    assert revs["2.1.1"] == ["Z", "Y", "X"]


def test_rev_ids(real):
    chip = real.find_chip("STM32G431RB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("Z", "0x2001"),
        ("Y", "0x2002"),
        ("X", "0x2003"),
    ]
    assert real.resolve_revision(chip, "0x2002").name == "Y"
    assert resolve_revision(real, chip, "X").name == "X"


def test_adc_answer_depends_on_revision(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {
        rev: {
            e["id"]
            for e in check(chip="STM32G431KB", peripheral="adc", silicon_revision=rev)[
                "errata"
            ]
        }
        for rev in ("Z", "Y", "X")
    }
    assert "st-stm32g4-431-low-resolution-end-disturbs-others" in ids["Z"] - ids["X"]
    assert "st-stm32g4-431-channel0-converted-instead" in ids["Y"] - ids["Z"] - ids["X"]
    # Synonyms from schema/peripherals.yaml reach the same records.
    lp = check(chip="STM32G431KB", peripheral="lptim", silicon_revision="X")
    assert {e["id"] for e in lp["errata"]} >= {
        "st-stm32g4-431-lptim-events-delayed-one-clock"
    }
