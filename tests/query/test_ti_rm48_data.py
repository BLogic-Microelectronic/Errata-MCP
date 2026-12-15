"""Checks on the RM48x data from TI SPNZ196G and SPNZ223B (data/ti/rm48)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RM48_DIR = DATA_DIR / "ti" / "rm48"

pytestmark = pytest.mark.skipif(not RM48_DIR.is_dir(), reason="RM48x data absent")

# SPNZ223B Table 1: fixed going from silicon revision C to D.
FIXED_IN_D = {"DEVICE#B064", "DEVICE#B071", "PBIST#4", "SSWF021#44", "STC#31"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _by_doc(real, doc):
    return {r.vendor_ref: r for r in real.records if r.source.document_id == doc}


def test_both_sheets_are_complete(real):
    c = _by_doc(real, "SPNZ196")
    d = _by_doc(real, "SPNZ223")
    assert len(c) == 51
    assert len(d) == 46
    # Revision D's sheet lists revision C's advisories minus the five fixed ones.
    assert set(c) - set(d) == FIXED_IN_D
    assert set(d) <= set(c)
    for doc, recs, rev in (("G", c, "C"), ("B", d, "D")):
        for ref, rec in recs.items():
            assert rec.id.startswith(f"ti-rm48-rev{rev.lower()}-"), ref
            assert list(rec.affected_silicon_revisions) == [rev], ref
            assert rec.source.document_revision == doc
            assert rec.source.date == "2016-05"
            assert rec.source.date_precision == "month"
            assert rec.source.section == ref
            assert not rec.unverified_fields, ref
            expected_fix = "D" if rev == "C" and ref in FIXED_IN_D else None
            assert rec.fixed_in_revision == expected_fix, ref


def test_the_same_advisory_reads_the_same_on_both_sheets(real):
    c = _by_doc(real, "SPNZ196")
    for ref, rec in _by_doc(real, "SPNZ223").items():
        assert rec.title == c[ref].title, ref
        assert rec.workaround == c[ref].workaround, ref


def test_rm48_chip_and_revisions(real):
    chip = real.find_chip("RM48L952ZWT")
    assert list(chip.part_numbers) == ["RM48x"]
    assert [r.name for r in chip.revisions] == ["C", "D"]
    assert real.find_chip("RM48L530PGE").key == chip.key


def test_revision_d_drops_the_fixed_errata(real):
    tools = make_core_tools(real)
    c = tools["get_errata"](chip="RM48L952ZWT", silicon_revision="C")
    d = tools["get_errata"](chip="RM48L952ZWT", silicon_revision="D")
    ref = {r.id: r.vendor_ref for r in real.records}
    refs_c = {ref[e["id"]] for e in c["errata"]}
    refs_d = {ref[e["id"]] for e in d["errata"]}
    assert len(refs_c) == 51 and len(refs_d) == 46
    assert refs_c - refs_d == FIXED_IN_D


def test_vim_peripheral_finds_the_phantom_interrupt(real):
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="RM48L952", peripheral="vim", silicon_revision="D")
    assert [e["id"] for e in out["errata"]] == ["ti-rm48-revd-interrupt-vim27"]
