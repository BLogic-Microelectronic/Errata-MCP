"""Checks on the STM32H7R3/H7R7/H7S3/H7S7 data from ST ES0596 (data/st/stm32h7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0596_FILE = DATA_DIR / "st" / "stm32h7" / "errata-es0596.yaml"

pytestmark = pytest.mark.skipif(not ES0596_FILE.is_file(), reason="ES0596 data absent")

PARTS = ["STM32H7R3xx", "STM32H7R7xx", "STM32H7S3xx", "STM32H7S7xx"]
FIXED_IN_B = {"2.2.5", "2.2.7", "2.2.8", "2.2.9", "2.10.1", "2.16.2"}
PARTLY_B = {"2.2.10", "2.2.11", "2.2.12", "2.2.13", "2.2.14"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0596_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0596"]
    # 97 rows of ES0596 Rev 10, Table 3, plus 2.21.2, whose row is printed as 2.20.3.
    assert len(recs) == 98
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("10", "2026-05-21")
    }
    assert all(list(r.part_numbers) == PARTS for r in recs)
    by_section = {r.source.section: r for r in recs}
    for s in FIXED_IN_B:
        assert list(by_section[s].affected_silicon_revisions) == ["Y"]
        assert by_section[s].fixed_in_revision == "B"
    for s in PARTLY_B:
        assert list(by_section[s].partially_affected_revisions) == ["B"]
        assert "2.1.0" in by_section[s].partially_affected_note
    # 2.16.1 (noisy receive line) is marked for revision B only.
    assert list(by_section["2.16.1"].affected_silicon_revisions) == ["B"]
    others = [r for s, r in by_section.items() if s not in FIXED_IN_B | {"2.16.1"}]
    assert all(list(r.affected_silicon_revisions) == ["Y", "B"] for r in others)
    assert all(r.fixed_in_revision is None for r in others)
    assert list(by_section["2.21.2"].unverified_fields) == ["affected_silicon_revisions"]
    assert by_section["2.21.2"].peripheral == "usb_otg_hs"
    assert by_section["2.20.3"].peripheral == "usb_otg_fs"


@pytest.mark.parametrize("chip_name", ["STM32H7R3V8", "STM32H7R7Z8", "STM32H7S3L8", "STM32H7S7A8"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Y", "0x1003"), ("B", "0x2000")]
    assert real.resolve_revision(chip, "0x2000").name == "B"
    assert resolve_revision(real, chip, "Y").name == "Y"


def test_qspi_answer_for_h7s7(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32H7S7L8", peripheral="qspi", silicon_revision="B")["errata"]}
    assert "st-stm32h7-7r3-xspi-calmax-always-reads-zero" in ids
    assert "st-stm32h7-7r3-hspi-csbound-prefetch-deadlock-no-dqs" in ids
    assert not any(i.startswith(("st-stm32u5-", "st-stm32h5-")) for i in ids)
