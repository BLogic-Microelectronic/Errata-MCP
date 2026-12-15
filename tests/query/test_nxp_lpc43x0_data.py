"""The shipped LPC43x0 data (reference-only, from NXP errata sheet ES_LPC43X0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc43x0").is_dir(), reason="shipped data not present"
)

ALL = ["LPC4370", "LPC4350", "LPC4330", "LPC4320", "LPC4310"]
EVERY = ["A", "C", "D", "F"]
LATER = ["C", "D", "F"]
FIRST = ["A"]
# vendor_ref: (section, page, affected, fixed in) from Tables 2 and 3 of
# ES_LPC43X0 Rev. 7.2; fixed in is the first later revision not listed
# (OTP.2: section 3.12 says fixed in 'D'). PWR.1 is listed under 4.2 in
# Table 3 but its text is section 4.3.
EXPECTED = {
    "BOOT.1": ("3.1", 7, FIRST, "C"),
    "C_CAN.1": ("3.2", 8, EVERY, None),
    "EMC.1": ("3.3", 9, EVERY, None),
    "EMC.2": ("3.4", 10, EVERY, None),
    "I2C.1": ("3.5", 11, EVERY, None),
    "IAP.1": ("3.6", 12, EVERY, None),
    "IDDA.1": ("3.7", 13, LATER, None),
    "ISP.1": ("3.8", 14, EVERY, None),
    "ISP.2": ("3.9", 15, LATER, None),
    "MCPWM.1": ("3.10", 16, EVERY, None),
    "OTP.1": ("3.11", 17, EVERY, None),
    "OTP.2": ("3.12", 18, ["A", "C"], "D"),
    "PMC.1": ("3.13", 20, EVERY, None),
    "SPIFI.1": ("3.14", 21, FIRST, "C"),
    "SRAM.1": ("3.15", 22, ["A", "C"], "D"),
    "USB.1": ("3.16", 24, EVERY, None),
    "USBROM.1": ("3.17", 25, FIRST, "C"),
    "USBROM.2": ("3.18", 27, EVERY, None),
    "USBROM.3": ("3.19", 29, EVERY, None),
    "USBROM.4": ("3.20", 31, EVERY, None),
    "SD/MMC.1": ("3.21", 32, EVERY, None),
    "RESET.1": ("3.22", 33, EVERY, None),
    "RESET.2": ("3.23", 34, EVERY, None),
    "RESET.3": ("3.24", 35, EVERY, None),
    "RTC.1": ("3.25", 36, EVERY, None),
    "IBAT.1": ("4.1", 37, EVERY, None),
    "IBAT.2": ("4.2", 37, FIRST, "C"),
    "PWR.1": ("4.3", 37, FIRST, "C"),
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def lpc43x0(dataset):
    return [r for r in dataset.records if r.family == "lpc43x0"]


def test_every_entry_once_with_its_facts(dataset):
    got = {}
    for r in lpc43x0(dataset):
        assert r.vendor_ref not in got
        got[r.vendor_ref] = (
            r.source.section,
            r.source.page,
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED


def test_records_cite_the_sheet_and_name_their_parts(dataset):
    for r in lpc43x0(dataset):
        assert r.reference_only
        assert list(r.part_numbers) == ALL
        assert r.source.document_id == "ES_LPC43X0"
        assert r.source.document_revision == "7.2"
        assert str(r.source.date) == "2023-02-07"
        assert not r.unverified_fields


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC4350", "A", 26),
        ("LPC4330FBD144", "C", 23),
        ("LPC4370", "D", 21),
        ("LPC4310", "F", 21),
        ("LPC4320", "rev C", 23),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
