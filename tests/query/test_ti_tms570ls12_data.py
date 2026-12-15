"""Checks on the TMS570LS12x/11x data from TI SPNZ199F and SPNZ218C (data/ti/tms570ls12)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
TMS_DIR = DATA_DIR / "ti" / "tms570ls12"

pytestmark = pytest.mark.skipif(not TMS_DIR.is_dir(), reason="TMS570LS12x data absent")

# SPNZ218C Table 1: fixed going from silicon revision B to C.
FIXED_IN_C = {"DEVICE#B064", "DEVICE#B071", "PBIST#4", "SSWF021#44", "STC#31"}
FLEXRAY = {"ERAY#52", "ERAY#58", "ERAY#59", "ERAY#60", "ERAY#61", "ERAY#68",
           "ERAY#69", "FTU#08", "FTU#19"}  # fmt: skip


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _by_doc(real, doc):
    return {r.vendor_ref: r for r in real.records if r.source.document_id == doc}


def test_both_sheets_are_complete(real):
    b = _by_doc(real, "SPNZ199")
    c = _by_doc(real, "SPNZ218")
    assert len(b) == 49
    assert len(c) == 44
    assert set(b) - set(c) == FIXED_IN_C
    assert set(c) <= set(b)
    assert FLEXRAY <= set(c)
    for doc, recs, rev in (("F", b, "B"), ("C", c, "C")):
        for ref, rec in recs.items():
            assert rec.id.startswith(f"ti-tms570ls12-rev{rev.lower()}-"), ref
            assert list(rec.affected_silicon_revisions) == [rev], ref
            assert rec.source.document_revision == doc
            assert rec.source.date == "2016-05"
            assert rec.source.section == ref
            assert not rec.unverified_fields, ref
            expected_fix = "C" if rev == "B" and ref in FIXED_IN_C else None
            assert rec.fixed_in_revision == expected_fix, ref
            if ref in FLEXRAY:
                assert rec.peripheral == "flexray", ref


def test_shared_advisories_match_rm48(real):
    # The Hercules sheets print the same text for an advisory they share.
    rm48 = _by_doc(real, "SPNZ223")
    for ref, rec in _by_doc(real, "SPNZ218").items():
        if ref in rm48:
            assert rec.title == rm48[ref].title, ref
            assert rec.workaround == rm48[ref].workaround, ref


def test_chip_and_revisions(real):
    chip = real.find_chip("TMS570LS1227ZWT")
    assert list(chip.part_numbers) == ["TMS570LS12x", "TMS570LS11x"]
    assert real.find_chip("TMS570LS1115PGE").key == chip.key
    assert [r.name for r in chip.revisions] == ["B", "C"]
    assert real.resolve_revision(chip, "C").name == "C"


@pytest.mark.parametrize(("revision", "count"), [("B", 49), ("C", 44)])
def test_errata_per_revision(real, revision, count):
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="TMS570LS1227", silicon_revision=revision)
    assert out["count"] == count


def test_eray_synonym_finds_flexray_errata(real):
    tools = make_core_tools(real)
    out = tools["get_errata"](
        chip="TMS570LS1227", peripheral="eray", silicon_revision="C"
    )
    assert out["count"] == len(FLEXRAY)
