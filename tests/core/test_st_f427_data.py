"""Checks on the STM32F427xx/STM32F429xx data from ST ES0206 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0206_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0206.yaml"

pytestmark = pytest.mark.skipif(not ES0206_FILE.is_file(), reason="ES0206 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0206_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0206"]
    assert len(recs) == 95  # limitations in ES0206 Rev 24, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata (Table 4) get no record.
    assert not {"2.2.16", "2.3.10", "2.7.2"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("24", "2026-07-16")
    }
    by_sec = {r.source.section: r for r in recs}
    assert by_sec["2.16.12"].peripheral == "ethernet"
    assert by_sec["2.14.1"].peripheral == "usb_otg_fs"
    assert by_sec["2.15.1"].peripheral == "usb_otg_hs"
    # Revision-specific rows of Table 3.
    assert list(by_sec["2.3.5"].affected_silicon_revisions) == ["A"]
    assert list(by_sec["2.3.11"].affected_silicon_revisions) == [
        "1",
        "3",
        "4",
        "5",
        "B",
    ]


def test_shared_rev_id(real):
    chip = real.find_chip("STM32F429ZI")
    assert list(chip.part_numbers) == ["STM32F427xx", "STM32F429xx"]
    assert [r.name for r in chip.revisions] == ["A", "Y", "1", "3", "4", "5", "B"]
    assert resolve_revision(real, chip, "0x1007").name == "1"
    # 4, 5 and B share REV_ID 0x2003, so the value alone is ambiguous.
    assert real.resolve_revision(chip, "0x2003") is None
    assert resolve_revision(real, chip, "B").name == "B"


def test_f427_queries(real):
    tools = make_query_tools(real)
    fmc = tools["check_before_coding"](
        chip="STM32F429ZI", peripheral="fmc", silicon_revision="A"
    )
    assert fmc["count"] > 0
    assert all(e["id"].startswith("st-stm32f4-427-") for e in fmc["errata"])
    late = tools["check_before_coding"](
        chip="STM32F427VG", peripheral="fsmc", silicon_revision="B"
    )
    assert late["count"] < fmc["count"]
