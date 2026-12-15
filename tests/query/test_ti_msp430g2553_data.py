"""Checks on the MSP430G2553 data from TI SLAZ440 (data/ti/msp430g2)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.errors import UnknownChipError
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ440_FILE = DATA_DIR / "ti" / "msp430g2" / "errata-slaz440.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ440_FILE.is_file(), reason="SLAZ440 data absent"
)

# Every advisory row of the SLAZ440K tables (sections 1, 3 and 4).
ADVISORIES = {
    "BCL12", "CPU4", "EEM20", "SYS15", "TA12", "TA16", "TA21", "TAB22",
    "USCI20", "USCI22", "USCI23", "USCI24", "USCI25", "USCI26", "USCI29",
    "USCI30", "USCI34", "USCI35", "USCI40", "XOSC5",
}  # fmt: skip


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz440_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ440"]
    assert {r.vendor_ref for r in recs} == ADVISORIES
    assert len(recs) == len(ADVISORIES)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("K", "2021-05-17")
    }
    for rec in recs:
        assert rec.id.startswith("ti-msp430g2-")
        assert list(rec.affected_silicon_revisions) == ["A", "B", "C"], rec.id
        assert rec.source.section == rec.vendor_ref
        assert not rec.unverified_fields, rec.id


def test_msp430g2553_chip_and_revisions(real):
    chip = real.find_chip("MSP430G2553")
    assert list(chip.part_numbers) == ["MSP430G2553"]
    assert [r.name for r in chip.revisions] == ["A", "B", "C"]
    assert real.find_chip("MSP430G2553IPW28").key == chip.key
    with pytest.raises(UnknownChipError):  # SLAZ440 covers the G2553 only
        real.find_chip("MSP430G2552")


def test_check_before_coding_for_i2c(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430G2553", peripheral="i2c", silicon_revision="C"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"USCI20", "USCI25", "USCI35"} <= refs
    assert "BCL12" not in refs
