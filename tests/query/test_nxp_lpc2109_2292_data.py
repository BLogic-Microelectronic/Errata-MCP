"""The shipped LPC2109/19/29 and LPC2292/94 data (reference-only, NXP
ES_LPC2109_19_29_00 and ES_LPC2292_94_00)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc2109").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and the contents list of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc2109": {
        "IAP.1": ("3.1", 5, ["A", "B"], None),
        "ADC.1": ("3.2", 6, ["A", "B"], None),
        "ADC.2": ("3.3", 6, ["A", "B"], None),
        "ADC.3": ("3.4", 7, ["A", "B"], None),
        "ADC.4": ("3.5", 7, ["A", "B"], None),
        "ADC.5": ("3.6", 8, ["A", "B"], None),
        "ADC.6": ("3.7", 8, ["A", "B"], None),
        "SPI.1": ("3.8", 8, ["A", "B"], None),
        "SPI.2": ("3.9", 9, ["A", "B"], None),
        "EXTINT.1": ("3.10", 9, ["A", "B"], None),
        "EXTINT.2": ("3.11", 10, ["A", "B"], None),
        "CAP.1": ("3.12", 10, ["A", "B"], None),
        "VPBDIV.1": ("3.13", 11, ["A", "B"], None),
        "CORE.1": ("3.14", 11, ["A", "B"], None),
        "Timer.1": ("3.15", 12, ["A", "B"], None),
        "PWM.1": ("3.16", 13, ["A", "B"], None),
        "Timer0.1": ("3.17", 13, ["A", "B"], None),
        "UART.1": ("3.18", 14, ["A", "B"], None),
        "CAN.1": ("3.19", 15, ["A", "B"], None),
        "CAN.2": ("3.20", 15, ["A", "B"], None),
        "CAN.3": ("3.21", 16, ["A", "B"], None),
        "CAN.4": ("3.22", 16, ["A", "B"], None),
        "CAN.5": ("3.23", 16, ["A", "B"], None),
        "CAN.6": ("3.24", 17, ["A", "B"], None),
        "CAN.7": ("3.25", 17, ["A", "B"], None),
        "Reset.1": ("3.26", 19, ["A"], "B"),
        "ADC.7": ("3.27", 20, ["A", "B"], None),
        "VIH.1": ("4.1", 21, ["A", "B"], None),
        "V3.1": ("4.2", 21, ["A", "B"], None),
        "AINx.1": ("4.3", 22, ["A", "B"], None),
        "Note.1": ("5.1", 22, ["A", "B"], None),
    },
    "lpc2292": {
        "IAP.1": ("3.1", 5, ["A", "B"], None),
        "ADC.1": ("3.2", 6, ["A", "B"], None),
        "ADC.2": ("3.3", 6, ["A", "B"], None),
        "ADC.3": ("3.4", 7, ["A", "B"], None),
        "ADC.4": ("3.5", 7, ["A", "B"], None),
        "ADC.5": ("3.6", 8, ["A", "B"], None),
        "ADC.6": ("3.7", 8, ["A", "B"], None),
        "SPI.1": ("3.8", 8, ["A", "B"], None),
        "SPI.2": ("3.9", 9, ["A", "B"], None),
        "EXTINT.1": ("3.10", 9, ["A", "B"], None),
        "EXTINT.2": ("3.11", 10, ["A", "B"], None),
        "CAP.1": ("3.12", 10, ["A", "B"], None),
        "VPBDIV.1": ("3.13", 11, ["A", "B"], None),
        "CORE.1": ("3.14", 11, ["A", "B"], None),
        "Timer.1": ("3.15", 12, ["A", "B"], None),
        "PWM.1": ("3.16", 13, ["A", "B"], None),
        "Timer0.1": ("3.17", 13, ["A", "B"], None),
        "UART.1": ("3.18", 14, ["A", "B"], None),
        "CAN.1": ("3.19", 15, ["A", "B"], None),
        "CAN.2": ("3.20", 15, ["A", "B"], None),
        "CAN.3": ("3.21", 16, ["A", "B"], None),
        "CAN.4": ("3.22", 16, ["A", "B"], None),
        "CAN.5": ("3.23", 16, ["A", "B"], None),
        "CAN.6": ("3.24", 17, ["A", "B"], None),
        "CAN.7": ("3.25", 18, ["A", "B"], None),
        "Reset.1": ("3.26", 18, ["A"], "B"),
        "ADC.7": ("3.27", 19, ["A", "B"], None),
        "VIH.1": ("4.1", 20, ["A", "B"], None),
        "V3.1": ("4.2", 20, ["A", "B"], None),
        "AINx.1": ("4.3", 21, ["A", "B"], None),
        "Note.1": ("5.1", 21, ["A", "B"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc2109": (
        "ES_LPC2109_19_29_00",
        "3",
        "2011-04-01",
        ["LPC2109", "LPC2119", "LPC2129"],
    ),
    "lpc2292": ("ES_LPC2292_94_00", "3", "2011-04-01", ["LPC2292", "LPC2294"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# (family, vendor_ref) of the entries tagged date-code
DATE_CODE = {("lpc2109", "IAP.1"), ("lpc2292", "IAP.1")}
# family: revision names in the revision map, oldest first
REVISIONS = {"lpc2109": ["A", "B"], "lpc2292": ["A", "B"]}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.mark.parametrize("family", sorted(EXPECTED))
def test_every_entry_once_with_its_facts(dataset, family):
    doc, rev, date, parts = SOURCE[family]
    got = {}
    for r in dataset.records:
        if r.family != family:
            continue
        assert r.vendor_ref not in got
        assert r.reference_only
        assert list(r.part_numbers) == ONLY.get(family, {}).get(r.vendor_ref, parts)
        assert r.source.document_id == doc
        assert r.source.document_revision == rev
        assert str(r.source.date) == date
        assert r.source.url == f"https://www.nxp.com/docs/en/errata/{doc}.pdf"
        assert list(r.unverified_fields) == UNVERIFIED.get(family, {}).get(
            r.vendor_ref, []
        )
        got[r.vendor_ref] = (
            r.source.section,
            r.source.page,
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED[family]


@pytest.mark.parametrize("family", sorted(EXPECTED))
def test_revision_map(dataset, family):
    maps = [m for m in dataset.revision_maps if m.family == family]
    assert len(maps) == 1
    m = maps[0]
    assert [r.name for r in m.revisions] == REVISIONS[family]
    assert [r.id_value for r in m.revisions] == REVISIONS[family]
    assert m.source.document_id == SOURCE[family][0]
    assert list(m.part_numbers) == SOURCE[family][3]
    assert not m.unverified_fields


def test_date_code_tags(dataset):
    tagged = {
        (r.family, r.vendor_ref)
        for r in dataset.records
        if r.family in EXPECTED and "date-code" in r.tags
    }
    assert tagged == DATE_CODE


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC2119FBD64", "A", 31),
        ("LPC2129FBD64", "B", 30),
        ("LPC2109FBD64", "B", 30),
        ("LPC2292FBD144", "A", 31),
        ("LPC2294HBD144", "B", 30),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
