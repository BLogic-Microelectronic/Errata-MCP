"""Checks on the TM4C123x data from TI SPMZ849 (data/ti/tm4c123)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SPMZ849_FILE = DATA_DIR / "ti" / "tm4c123" / "errata-spmz849.yaml"

pytestmark = pytest.mark.skipif(
    not SPMZ849_FILE.is_file(), reason="SPMZ849 data absent"
)

# Table 2 of SPMZ849F: the advisories that do not affect both revisions.
REV6_ONLY = {"MEM#03", "MEM#04", "SYSCTL#20"}
REV7_ONLY = {"MEM#07", "MEM#10", "MEM#11"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_spmz849_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SPMZ849"]
    assert len(recs) == 73
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 73
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("F", "2016-04-30")
    }
    for ref, rec in refs.items():
        assert rec.id.startswith("ti-tm4c123-"), ref
        assert rec.source.section == ref
        assert not rec.unverified_fields, ref
        if ref in REV6_ONLY:
            assert list(rec.affected_silicon_revisions) == ["6"], ref
            assert rec.fixed_in_revision == "7", ref
        elif ref in REV7_ONLY:
            assert list(rec.affected_silicon_revisions) == ["7"], ref
            assert rec.fixed_in_revision is None, ref
        else:
            assert list(rec.affected_silicon_revisions) == ["6", "7"], ref


def test_tm4c123_chip_and_revisions(real):
    chip = real.find_chip("TM4C123GH6PM")
    assert list(chip.part_numbers) == ["TM4C123x"]
    assert real.find_chip("TM4C1233H6PM").key == chip.key
    assert [r.name for r in chip.revisions] == ["6", "7"]
    assert real.resolve_revision(chip, "1.1").name == "6"
    assert real.resolve_revision(chip, "1.2").name == "7"


def test_revision_6_leaves_out_rev7_only_eeprom_advisories(real):
    tools = make_query_tools(real)

    def refs(rev):
        got = tools["check_before_coding"](
            chip="TM4C123GH6PM", peripheral="flash", silicon_revision=rev
        )
        return {e["vendor_ref"] for e in got["errata"]}

    assert {"MEM#03", "MEM#04"} <= refs("6")
    assert not {"MEM#07", "MEM#10"} & refs("6")
    assert {"MEM#07", "MEM#10"} <= refs("7")
    assert not {"MEM#03", "MEM#04"} & refs("7")
