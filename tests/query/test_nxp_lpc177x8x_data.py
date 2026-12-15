"""The shipped LPC177x/8x data (reference-only, from NXP errata sheet ES_LPC177X_8X)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc177x8x").is_dir(), reason="shipped data not present"
)

ALL = [
    "LPC1788", "LPC1787", "LPC1786", "LPC1785",
    "LPC1778", "LPC1777", "LPC1776", "LPC1774",
]  # fmt: skip
OLD = ["-", "A", "E"]
EVERY = ["-", "A", "E", "F"]
# vendor_ref: (section, page, affected, fixed in) from Tables 2, 3 and 4 of
# ES_LPC177X_8X Rev. 4.2; fixed in is the first later revision not listed
# (DPD.1: section 4.1 says fixed in 'A').
EXPECTED = {
    "ADC.1": ("3.1", 6, OLD, "F"),
    "ADC.2": ("3.2", 7, OLD, "F"),
    "APB.1": ("3.3", 7, EVERY, None),
    "ETHERNET.1": ("3.4", 8, OLD, "F"),
    "I2C.1": ("3.5", 9, EVERY, None),
    "IAP.1": ("3.6", 10, EVERY, None),
    "IBAT.1": ("3.7", 11, EVERY, None),
    "ISP.1": ("3.8", 12, OLD, "F"),
    "PBOOST.1": ("3.9", 13, OLD, "F"),
    "RTC.1": ("3.10", 13, EVERY, None),
    "USART.1": ("3.11", 14, OLD, "F"),
    "USART.2": ("3.12", 15, OLD, "F"),
    "USB.1": ("3.13", 16, OLD, "F"),
    "WDT.1": ("3.14", 17, OLD, "F"),
    "DPD.1": ("4.1", 18, ["-"], "A"),
    "Note.1": ("5.1", 18, EVERY, None),
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def lpc177x8x(dataset):
    return [r for r in dataset.records if r.family == "lpc177x8x"]


def test_every_entry_once_with_its_facts(dataset):
    got = {}
    for r in lpc177x8x(dataset):
        assert r.vendor_ref not in got
        got[r.vendor_ref] = (
            r.source.section,
            r.source.page,
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED


def test_records_cite_the_sheet_and_name_their_parts(dataset):
    for r in lpc177x8x(dataset):
        assert r.reference_only
        assert list(r.part_numbers) == ALL
        assert r.source.document_id == "ES_LPC177X_8X"
        assert r.source.document_revision == "4.2"
        assert str(r.source.date) == "2022-01-11"
        assert not r.unverified_fields


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC1788", "-", 16),
        ("LPC1788FBD208", "A", 15),
        ("LPC1778", "E", 15),
        ("LPC1774", "F", 6),
        ("LPC1776", "rev E", 15),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
