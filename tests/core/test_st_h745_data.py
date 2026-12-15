"""Checks on the STM32H745/H747/H755/H757 data from ST ES0445 (data/st/stm32h7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0445_FILE = DATA_DIR / "st" / "stm32h7" / "errata-es0445.yaml"

pytestmark = pytest.mark.skipif(not ES0445_FILE.is_file(), reason="ES0445 data absent")

ALL = ["U", "V", "T", "4", "5", "6"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0445_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0445"]
    assert len(recs) == 116  # rows of ES0445 Rev 7, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2026-10-30")
    }
    # Table 3 has a single column, so every record names all six revisions.
    assert all(list(r.affected_silicon_revisions) == ALL for r in recs)
    by_sec = {r.source.section: r for r in recs}
    assert list(by_sec["2.3.5"].unverified_fields) == ["affected_silicon_revisions"]
    assert by_sec["2.3.14"].peripheral == "fsmc"
    assert {by_sec[f"2.14.{i}"].peripheral for i in range(1, 6)} == {"dsi"}
    # Table 4 documentation errata get no record.
    assert not {"2.3.10", "2.6.5", "2.7.5", "2.7.6", "2.19.4"} & set(by_sec)


def test_h745_revision_ids(real):
    chip = real.find_chip("STM32H745ZI")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("U", "0x2003"),
        ("V", "0x2003"),
        ("T", "0x2007"),
        ("4", "0x2007"),
        ("5", "0x2007"),
        ("6", "0x2007"),
    ]
    for part in ("STM32H747XI", "STM32H755II", "STM32H757AI", "STM32H745BG"):
        assert real.find_chip(part).family == "stm32h7"
    # The H743 group is a different chip group with its own revisions.
    assert real.find_chip("STM32H743ZI").key != chip.key


def test_h745_queries(real):
    check = make_query_tools(real)["check_before_coding"]
    dsi = check(chip="STM32H747XI", peripheral="dsihost", silicon_revision="V")
    assert dsi["count"] >= 5
    core = check(chip="STM32H745ZI", peripheral="core", silicon_revision="0x2007")
    ids = {e["id"] for e in core["errata"]}
    assert "st-stm32h7-745-m4-store-before-exception-return-wrong-vector" in ids
    assert "st-stm32h7-745-write-through-load-stale-data" in ids
