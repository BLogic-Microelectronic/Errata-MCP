"""Checks on the STM32H742/H743/H750/H753 data from ST ES0392 (data/st/stm32h7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0392_FILE = DATA_DIR / "st" / "stm32h7" / "errata-es0392.yaml"

pytestmark = pytest.mark.skipif(not ES0392_FILE.is_file(), reason="ES0392 data absent")

ALL = ["Y", "W", "X", "V", "T", "4", "5", "6"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0392_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0392"]
    assert len(recs) == 158  # rows of ES0392 Rev 16, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("16", "2026-10-30")
    }
    revs = {r.source.section: list(r.affected_silicon_revisions) for r in recs}
    assert revs["2.2.2"] == ["Y", "W"]
    assert revs["2.2.17"] == ALL[2:]
    assert revs["2.1.1"] == ALL
    # Table 4 documentation errata get no record.
    assert not {
        "2.2.26",
        "2.5.5",
        "2.6.6",
        "2.6.7",
        "2.14.1",
        "2.19.2",
        "2.19.7",
    } & set(revs)


def test_h743_revision_ids(real):
    chip = real.find_chip("STM32H743ZI")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("Y", "0x1003"),
        ("W", "0x1003"),
        ("X", "0x2001"),
        ("V", "0x2003"),
        ("T", "0x2007"),
        ("4", "0x2007"),
        ("5", "0x2007"),
        ("6", "0x2007"),
    ]
    for part in ("STM32H742VG", "STM32H750VB", "STM32H753ZI"):
        assert real.find_chip(part).family == "stm32h7"


def test_h743_queries(real):
    check = make_query_tools(real)["check_before_coding"]
    y = check(chip="STM32H743ZI", peripheral="clock", silicon_revision="Y")
    v = check(chip="STM32H743ZI", peripheral="clock", silicon_revision="V")
    assert y["count"] > v["count"] >= 1
    # Y and W share a REV_ID and the same errata, so the answer covers both.
    shared = check(chip="STM32H743ZI", peripheral="clock", silicon_revision="0x1003")
    assert [e["id"] for e in shared["errata"]] == [e["id"] for e in y["errata"]]
    # MDMA and BDMA are DMA synonyms; LTDC has its own key.
    mdma = check(chip="STM32H743ZI", peripheral="mdma", silicon_revision="V")
    assert "st-stm32h7-743-mdma-reserved-write-no-error" in {
        e["id"] for e in mdma["errata"]
    }
    ltdc = check(chip="STM32H750VB", peripheral="ltdc", silicon_revision="V")
    assert ltdc["count"] == 1
    eth = check(chip="STM32H753ZI", peripheral="eth", silicon_revision="V")
    assert "st-stm32h7-743-ts-status-cleared-by-alias-write" in {
        e["id"] for e in eth["errata"]
    }
