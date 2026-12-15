"""Checks on the MSP430FR2355 data from TI SLAZ695 (data/ti/msp430fr2355)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ695_FILE = DATA_DIR / "ti" / "msp430fr2355" / "errata-slaz695.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ695_FILE.is_file(), reason="SLAZ695 data absent"
)

# Every advisory row of the SLAZ695J tables (sections 1, 3 and 4).
ADVISORIES = {
    "CPU21", "CPU22", "CPU40", "CPU46", "CS13", "EEM23", "PMM32", "RTC15",
    "TB25", "USCI42", "USCI45", "USCI47", "USCI50",
}  # fmt: skip


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz695_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ695"]
    assert {r.vendor_ref for r in recs} == ADVISORIES
    assert len(recs) == len(ADVISORIES)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("J", "2021-08-27")
    }
    for rec in recs:
        assert rec.id.startswith("ti-msp430fr2355-")
        assert list(rec.affected_silicon_revisions) == ["B"], rec.id
        assert rec.source.section == rec.vendor_ref
        assert not rec.unverified_fields, rec.id


def test_msp430fr2355_chip_and_revision(real):
    chip = real.find_chip("MSP430FR2355")
    assert list(chip.part_numbers) == ["MSP430FR2355"]
    assert [r.name for r in chip.revisions] == ["B"]
    assert real.resolve_revision(chip, "0x20").name == "B"


def test_check_before_coding_for_spi(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430FR2355", peripheral="spi", silicon_revision="B"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"USCI45", "USCI47", "USCI50"} <= refs
    assert "USCI42" not in refs  # UART only
