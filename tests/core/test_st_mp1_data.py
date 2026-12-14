"""Checks on the STM32MP1 data from ST ES0438 (STM32MP15) and ES0539 (STM32MP13) (data/st/stm32mp1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from errata_guard.core import load_dataset, resolve_revision
from errata_guard.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
FAMILY_DIR = DATA_DIR / "st" / "stm32mp1"

pytestmark = pytest.mark.skipif(
    not (FAMILY_DIR / "errata-es0438.yaml").is_file(), reason="STM32MP1 data absent"
)

MP15 = ["STM32MP151x", "STM32MP153x", "STM32MP157x"]
MP13 = ["STM32MP131x", "STM32MP133x", "STM32MP135x"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real, doc):
    return [r for r in real.records if r.source.document_id == doc]


@pytest.mark.parametrize(
    "doc, rev, date, count, parts, prefix",
    [
        ("ES0438", "13", "2025-10-28", 119, MP15, "st-stm32mp1-151-"),
        ("ES0539", "6", "2025-07-04", 74, MP13, "st-stm32mp1-131-"),
    ],
)
def test_sheet_is_complete(real, doc, rev, date, count, parts, prefix):
    recs = _recs(real, doc)
    assert len(recs) == count  # rows of Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {(rev, date)}
    assert all(list(r.part_numbers) == parts for r in recs)
    assert all(r.id.startswith(prefix) and r.family == "stm32mp1" for r in recs)


def test_es0438_revisions(real):
    by_section = {r.source.section: r for r in _recs(real, "ES0438")}
    # Arm Cortex-M4 row whose function name has a hyphen (Table 3).
    assert list(by_section["2.2.2"].affected_silicon_revisions) == ["B", "Z", "Y"]
    # Fixed in Z (Table 3: A - -) and in Y (P P -).
    assert list(by_section["2.3.7"].affected_silicon_revisions) == ["B"]
    assert by_section["2.3.7"].fixed_in_revision == "Z"
    assert list(by_section["2.3.22"].affected_silicon_revisions) == ["B", "Z"]
    assert by_section["2.3.22"].fixed_in_revision == "Y"


def test_es0539_marks_both_revisions(real):
    recs = _recs(real, "ES0539")
    assert all(list(r.affected_silicon_revisions) == ["Z", "Y"] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)


def test_core_errata_carry_arm_ids(real):
    for doc in ("ES0438", "ES0539"):
        by_section = {r.source.section: r for r in _recs(real, doc)}
        assert by_section["2.1.1"].vendor_ref == "Arm 844169"
        assert by_section["2.1.5"].vendor_ref == "Arm 804069"
    by_section = {r.source.section: r for r in _recs(real, "ES0438")}
    assert by_section["2.2.2"].vendor_ref == "Arm 776924"


@pytest.mark.parametrize("chip_name", ["STM32MP151A", "STM32MP153C", "STM32MP157F"])
def test_mp15_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("B", "0x2000"),
        ("Z", "0x2001"),
        ("Y", "0x2003"),
    ]
    assert real.resolve_revision(chip, "0x2003").name == "Y"
    assert resolve_revision(real, chip, "Z").name == "Z"


@pytest.mark.parametrize("chip_name", ["STM32MP131A", "STM32MP133D", "STM32MP135F"])
def test_mp13_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", None), ("Y", "0x1003")]
    assert real.resolve_revision(chip, "0x1003").name == "Y"


def test_eth_answer_stays_on_its_line(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32MP135F", peripheral="ethernet", silicon_revision="Y")["errata"]}
    assert "st-stm32mp1-131-eth-no-fatal-bus-error-with-posted-write" in ids
    assert not any(i.startswith("st-stm32mp1-151-") for i in ids)
    ids = {e["id"] for e in check(chip="STM32MP157C", peripheral="ddr", silicon_revision="B")["errata"]}
    assert "st-stm32mp1-151-ddrphyc-zq-leakage-after-reset" in ids
