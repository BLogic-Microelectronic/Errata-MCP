"""The shipped LPC2212/14, LPC3220, LPC2365/67, LPC2361 and LPC2362 data (reference-only,
NXP ES_LPC2212_14_00, ES_LPC3220, ES_LPC2365_67, ES_LPC2361 and ES_LPC2362)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc2212").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and the contents list of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc2212": {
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
        "Reset.1": ("3.19", 16, ["A"], "B"),
        "ADC.7": ("3.20", 17, ["A", "B"], None),
        "VIH.1": ("4.1", 18, ["A", "B"], None),
        "V3.1": ("4.2", 18, ["A", "B"], None),
        "AINx.1": ("4.3", 19, ["A", "B"], None),
        "Note.1": ("5.1", 19, ["A", "B"], None),
    },
    "lpc3220": {
        "DMA.1": ("3.1", 4, ["-", "A"], None),
        "NOR.1": ("3.2", 6, ["-", "A"], None),
        "DDR.2": ("3.3", 8, ["-", "A"], None),
        "DDR.1": ("3.4", 10, ["-", "A"], None),
        "RTC.1": ("3.5", 11, ["-", "A"], None),
        "INT.1": ("3.6", 11, ["-"], "A"),
        "MCPWM.1": ("3.7", 12, ["-", "A"], None),
        "HSUART.1": ("3.8", 13, ["-", "A"], None),
        "USB.1": ("3.9", 14, ["-", "A"], None),
        "ESD.1": ("4.1", 14, ["-"], "A"),
    },
    "lpc2365": {
        "ADC.1": ("3.1", 5, ["A", "B", "D"], None),
        "Core.1": ("3.2", 6, ["A", "B", "D"], None),
        "Deep power-down.1": ("3.3", 6, ["A", "B"], "D"),
        "Ethernet.1": ("3.4", 7, ["A", "B", "D"], None),
        "Flash.1": ("3.5", 7, ["A"], "B"),
        "MAM.1": ("3.6", 8, ["A"], "B"),
        "VBAT.1": ("3.7", 8, ["A", "B"], "D"),
        "VBAT.2": ("3.8", 9, ["A", "B", "D"], None),
        "Note.1": ("5.1", 9, ["A", "B", "D"], None),
        "Note.2": ("5.2", 9, ["D"], None),
    },
    "lpc2361": {
        "ADC.1": ("3.1", 5, ["B", "D"], None),
        "CAN.1": ("3.2", 6, ["B"], "D"),
        "Core.1": ("3.3", 7, ["B", "D"], None),
        "Deep power-down.1": ("3.4", 7, ["B"], "D"),
        "USB.1": ("3.5", 8, ["B", "D"], None),
        "VBAT.1": ("3.6", 9, ["B"], "D"),
        "VBAT.2": ("3.7", 9, ["B", "D"], None),
        "Note.1": ("5.1", 10, ["B", "D"], None),
        "Note.2": ("5.2", 10, ["D"], None),
    },
    "lpc2362": {
        "ADC.1": ("3.1", 5, ["B", "D"], None),
        "CAN.1": ("3.2", 6, ["B"], "D"),
        "Core.1": ("3.3", 6, ["B", "D"], None),
        "Deep power-down.1": ("3.4", 7, ["B"], "D"),
        "Ethernet.1": ("3.5", 7, ["B", "D"], None),
        "USB.1": ("3.6", 8, ["B", "D"], None),
        "VBAT.1": ("3.7", 9, ["B"], "D"),
        "VBAT.2": ("3.8", 9, ["B", "D"], None),
        "Note.1": ("5.1", 10, ["B", "D"], None),
        "Note.2": ("5.2", 10, ["D"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc2212": ("ES_LPC2212_14_00", "3", "2011-04-01", ["LPC2212", "LPC2214"]),
    "lpc3220": ("ES_LPC3220", "9", "2011-06-01", ["LPC3220"]),
    "lpc2365": ("ES_LPC2365_67", "6.1", "2012-07-01", ["LPC2365", "LPC2367"]),
    "lpc2361": ("ES_LPC2361", "8.1", "2012-07-01", ["LPC2361"]),
    "lpc2362": ("ES_LPC2362", "7.1", "2012-07-01", ["LPC2362"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# (family, vendor_ref) of the entries tagged date-code
DATE_CODE = {("lpc2212", "IAP.1")}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc2212": ["A", "B"],
    "lpc3220": ["-", "A"],
    "lpc2365": ["A", "B", "D"],
    "lpc2361": ["B", "D"],
    "lpc2362": ["B", "D"],
}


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
        ("LPC2212FBD144", "A", 24),
        ("LPC2214FBD144", "B", 23),
        ("LPC3220FET296", "-", 10),
        ("LPC3220FET296", "A", 8),
        ("LPC2365FBD100", "A", 9),
        ("LPC2367FBD100", "D", 6),
        ("LPC2361FBD100", "B", 8),
        ("LPC2362FBD100", "D", 7),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
