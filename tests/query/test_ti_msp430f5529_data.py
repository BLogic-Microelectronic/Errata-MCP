"""Checks on the MSP430F5529 data from TI SLAZ314 (data/ti/msp430f5529)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ314_FILE = DATA_DIR / "ti" / "msp430f5529" / "errata-slaz314.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ314_FILE.is_file(), reason="SLAZ314 data absent"
)

REVISIONS = ["C", "D", "E", "F", "G", "H", "I", "K"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz314_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ314"]
    assert len(recs) == 85
    assert len({r.vendor_ref for r in recs}) == 85
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("AD", "2021-05-19")
    }
    for rec in recs:
        assert rec.id.startswith("ti-msp430f5529-")
        assert rec.source.section == rec.vendor_ref
        assert not rec.unverified_fields, rec.id
        revs = list(rec.affected_silicon_revisions)
        assert revs == sorted(revs, key=REVISIONS.index), rec.id
        if revs[-1] == "K":
            assert rec.fixed_in_revision is None, rec.id
        else:
            nxt = REVISIONS[REVISIONS.index(revs[-1]) + 1]
            assert rec.fixed_in_revision == nxt, rec.id


def test_revision_specific_rows(real):
    by_ref = {
        r.vendor_ref: r for r in real.records if r.source.document_id == "SLAZ314"
    }
    assert list(by_ref["ADC29"].affected_silicon_revisions) == ["E"]
    assert list(by_ref["BSL6"].affected_silicon_revisions) == ["F", "G", "H"]
    assert list(by_ref["USB11"].affected_silicon_revisions) == ["I"]
    assert by_ref["ADC25"].fixed_in_revision == "K"


def test_msp430f5529_chip_and_revision(real):
    chip = real.find_chip("MSP430F5529")
    assert list(chip.part_numbers) == ["MSP430F5529"]
    assert [r.name for r in chip.revisions] == REVISIONS
    assert real.resolve_revision(chip, "0x12").name == "C"
    assert real.resolve_revision(chip, "0x19").name == "K"


def test_check_before_coding_for_usb_on_k(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430F5529", peripheral="usbd", silicon_revision="K"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"USB10", "USB12", "SYS18"} <= refs
    assert not {"USB4", "USB6", "USB8", "USB9"} & refs  # fixed before K
