"""Checks on the STM32MP2 data from ST ES0598 (STM32MP23xx/25xx) and ES0628
(STM32MP21xA/C/D/F) in data/st/stm32mp2."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from errata_guard.core import load_dataset, resolve_revision
from errata_guard.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0598_FILE = DATA_DIR / "st" / "stm32mp2" / "errata-es0598.yaml"
ES0628_FILE = DATA_DIR / "st" / "stm32mp2" / "errata-es0628.yaml"

pytestmark = pytest.mark.skipif(
    not (ES0598_FILE.is_file() and ES0628_FILE.is_file()), reason="STM32MP2 data absent"
)

MP23 = ["STM32MP231x", "STM32MP233x", "STM32MP235x"]
MP25 = ["STM32MP251x", "STM32MP253x", "STM32MP255x", "STM32MP257x"]
MP21 = ["STM32MP211x", "STM32MP213x", "STM32MP215x"]
# Rows of ES0598 Rev 6 Table 3 marked for revision B only (B exists on STM32MP25xx only).
B_ONLY = {"2.3.7", "2.3.8", "2.3.11", "2.3.12", "2.10.2"}
A35_REFS = {
    "2.1.1": "Arm 1608096",
    "2.1.2": "Arm 799764",
    "2.1.3": "Arm 2252746",
    "2.1.4": "Arm 1010162",
    "2.1.5": "Arm 857487",
    "2.1.6": "Arm 801757",
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real, doc):
    return [r for r in real.records if r.source.document_id == doc]


def test_es0598_is_complete(real):
    recs = _recs(real, "ES0598")
    assert len(recs) == 99  # rows of ES0598 Rev 6, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {("6", "2026-05-27")}
    assert all(r.id.startswith("st-stm32mp2-25-") and r.family == "stm32mp2" for r in recs)
    for r in recs:
        if r.source.section in B_ONLY:
            assert list(r.part_numbers) == MP25
            assert list(r.affected_silicon_revisions) == ["B"]
            assert r.fixed_in_revision == "Y"
        else:
            assert list(r.part_numbers) == MP23 + MP25
    # 2.10.4 (layer 1 YUV) applies to Y and X only.
    l1 = next(r for r in recs if r.source.section == "2.10.4")
    assert list(l1.affected_silicon_revisions) == ["Y", "X"]


def test_es0628_is_complete(real):
    recs = _recs(real, "ES0628")
    assert len(recs) == 58  # rows of ES0628 Rev 1, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {("1", "2025-08-22")}
    assert all(r.id.startswith("st-stm32mp2-21-") for r in recs)
    assert all(list(r.part_numbers) == MP21 for r in recs)
    fixed_in_z = {r.source.section for r in recs if r.fixed_in_revision == "Z"}
    assert fixed_in_z == {"2.3.3", "2.3.7", "2.3.10", "2.3.11", "2.3.12", "2.3.13", "2.3.14"}


@pytest.mark.parametrize("doc", ["ES0598", "ES0628"])
def test_cortex_a35_vendor_refs(real, doc):
    recs = {r.source.section: r for r in _recs(real, doc)}
    for section, ref in A35_REFS.items():
        assert recs[section].vendor_ref == ref
        assert recs[section].peripheral == "core"


@pytest.mark.parametrize("chip_name", ["STM32MP257F", "STM32MP251A"])
def test_rev_ids_mp25(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("B", "0x0"), ("Y", "0x11"), ("X", "0x12")]
    assert real.resolve_revision(chip, "0x12").name == "X"
    assert resolve_revision(real, chip, "B").name == "B"


def test_rev_ids_mp23_and_mp21(real):
    mp23 = real.find_chip("STM32MP235C")
    assert [(r.name, r.id_value) for r in mp23.revisions] == [("Y", "0x11"), ("X", "0x12")]
    mp21 = real.find_chip("STM32MP215F")
    assert [(r.name, r.id_value) for r in mp21.revisions] == [("A", "0x1000"), ("Z", "0x1001")]
    assert real.resolve_revision(mp21, "0x1001").name == "Z"


def test_rev_b_rows_stay_off_mp23(real):
    get = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in get(chip="STM32MP235C", peripheral="ltdc")["errata"]}
    assert "st-stm32mp2-25-ltdc-layer1-yuv-planar-not-read" in ids
    # 2.10.2 (all layers, revision B only) is a STM32MP25 erratum.
    assert not any("yuv420-multibuffer" in i for i in ids)
    ids25 = {e["id"] for e in get(chip="STM32MP257F", peripheral="ltdc")["errata"]}
    assert "st-stm32mp2-25-ltdc-yuv420-multibuffer-not-read" in ids25
    # The STM32MP21 records stay on their own parts.
    assert not any(i.startswith("st-stm32mp2-21-") for i in ids | ids25)
