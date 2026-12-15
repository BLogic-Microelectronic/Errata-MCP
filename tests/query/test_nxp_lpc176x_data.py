"""The shipped LPC176x data (reference-only, from NXP errata sheet ES_LPC176X)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc176x").is_dir(), reason="shipped data not present"
)

ALL = ["LPC1769", "LPC1768", "LPC1767", "LPC1766", "LPC1765", "LPC1764", "LPC1763"]
# vendor_ref: (section, page, affected, fixed in) from Tables 2 and 4 of
# ES_LPC176X Rev. 10.6; fixed in is the first later revision not ticked.
EXPECTED = {
    "ADC.1": ("3.1", 7, ["-", "A"], "C"),
    "ADC.2": ("3.2", 8, ["-", "A", "C"], None),
    "ADC.3": ("3.3", 9, ["-", "A", "C"], None),
    "Ethernet.1": ("3.4", 10, ["-", "A", "C"], None),
    "GPIO.1": ("3.5", 11, ["-", "A", "C"], None),
    "GPIO.2": ("3.6", 12, ["-", "A"], "C"),
    "I2C.1": ("3.7", 12, ["-", "A", "C"], None),
    "I2S.1": ("3.8", 13, ["-", "A"], "C"),
    "IBAT.1": ("3.9", 14, ["-", "A", "C"], None),
    "MCPWM.1": ("3.10", 15, ["-"], "A"),
    "PCLKSELx.1": ("3.11", 16, ["-", "A", "C"], None),
    "PLL0.1": ("3.12", 17, ["-", "A"], "C"),
    "PWM.1": ("3.13", 18, ["-", "A", "C"], None),
    "RTC.1": ("3.14", 18, ["-"], "A"),
    "USB.1": ("3.15", 19, ["-", "A"], "C"),
    "VDD(REG)(3V3).1": ("3.16", 20, ["-"], "A"),
    "Note.1": ("5.1", 20, ["-", "A", "C"], None),
    "Note.2": ("5.2", 20, ["-", "A", "C"], None),
}
ONLY = {
    "Ethernet.1": ["LPC1769", "LPC1768", "LPC1767", "LPC1766", "LPC1764"],
    "I2S.1": ["LPC1769", "LPC1768", "LPC1767", "LPC1766", "LPC1765", "LPC1763"],
    "USB.1": ["LPC1769", "LPC1768", "LPC1766", "LPC1765"],
    "Note.1": ["LPC1769", "LPC1768", "LPC1766", "LPC1765", "LPC1764"],
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def lpc176x(dataset):
    return [r for r in dataset.records if r.family == "lpc176x"]


def test_every_entry_once_with_its_facts(dataset):
    got = {}
    for r in lpc176x(dataset):
        assert r.vendor_ref not in got
        got[r.vendor_ref] = (
            r.source.section,
            r.source.page,
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED


def test_records_cite_the_sheet_and_name_their_parts(dataset):
    for r in lpc176x(dataset):
        assert r.reference_only
        assert list(r.part_numbers) == ONLY.get(r.vendor_ref, ALL)
        assert r.source.document_id == "ES_LPC176X"
        assert r.source.document_revision == "10.6"
        assert str(r.source.date) == "2022-01-11"
        assert not r.unverified_fields


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC1768", "-", 18),
        ("LPC1768FBD100", "A", 15),
        ("LPC1769", "C", 10),
        ("LPC1763", "-", 15),
        ("LPC1765", "rev A", 14),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
