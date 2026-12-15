"""Checks on the MSP430FR5994 data from TI SLAZ681 (data/ti/msp430fr5994)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ681_FILE = DATA_DIR / "ti" / "msp430fr5994" / "errata-slaz681.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ681_FILE.is_file(), reason="SLAZ681 data absent"
)

# Every advisory row of the SLAZ681O tables (sections 1, 2 and 4).
ADVISORIES = {
    "ADC42", "ADC65", "ADC67", "ADC69", "ADC70", "ADC71", "CPU21", "CPU22",
    "CPU40", "CPU46", "CPU47", "CS12", "PMM31", "PMM32", "RTC12", "TB25",
    "USCI42", "USCI45", "USCI47", "USCI50",
}  # fmt: skip


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz681_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ681"]
    assert {r.vendor_ref for r in recs} == ADVISORIES
    assert len(recs) == len(ADVISORIES)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("O", "2021-08-25")
    }
    for rec in recs:
        assert rec.id.startswith("ti-msp430fr5994-")
        assert list(rec.affected_silicon_revisions) == ["C"], rec.id
        assert rec.source.section == rec.vendor_ref
        assert not rec.unverified_fields, rec.id


def test_msp430fr5994_chip_and_revision(real):
    chip = real.find_chip("MSP430FR5994")
    assert list(chip.part_numbers) == ["MSP430FR5994"]
    assert [r.name for r in chip.revisions] == ["C"]
    assert real.resolve_revision(chip, "0x21").name == "C"


def test_check_before_coding_for_spi(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430FR5994", peripheral="spi", silicon_revision="C"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"USCI45", "USCI47", "USCI50"} <= refs
    assert "USCI42" not in refs  # UART only


def test_check_before_coding_for_adc(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430FR5994", peripheral="adc", silicon_revision="C"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"ADC42", "ADC65", "ADC67", "ADC69", "ADC70", "ADC71"} <= refs
