"""The shipped LPC2377, LPC2387, LPC2458, LPC2460, LPC2420, LPC3240, LPC3230 data (reference-only, NXP ES_LPC2377, ES_LPC2387, ES_LPC2458, ES_LPC2460, ES_LPC2420, ES_LPC3240, ES_LPC3230)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc2377").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and the contents list of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc2377": {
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
    "lpc2387": {
        "ADC.1": ("3.1", 5, ["-"], "A"),
        "ADC.2": ("3.2", 6, ["-", "A", "B", "D"], None),
        "CAN.1": ("3.3", 7, ["-", "A", "B"], "D"),
        "Core.1": ("3.4", 8, ["-", "A", "B", "D"], None),
        "Deep power-down.1": ("3.5", 9, ["-", "A", "B"], "D"),
        "Ethernet.1": ("3.6", 9, ["-"], "A"),
        "Ethernet.2": ("3.7", 10, ["-"], "A"),
        "Ethernet.3": ("3.8", 10, ["-"], "A"),
        "Ethernet.4": ("3.9", 11, ["-", "A", "B", "D"], None),
        "Flash.1": ("3.10", 12, ["-", "A"], "B"),
        "I2S.1": ("3.11", 12, ["-"], "A"),
        "MAM.1": ("3.12", 13, ["-", "A"], "B"),
        "PLL.1": ("3.13", 13, ["-"], "A"),
        "SRAM.1": ("3.14", 14, ["-"], "A"),
        "USB.1": ("3.15", 14, ["-"], "A"),
        "USB.2": ("3.16", 14, ["-"], "A"),
        "USB.3": ("3.17", 15, ["-"], "A"),
        "USB.4": ("3.18", 16, ["-", "A", "B", "D"], None),
        "VBAT.1": ("3.19", 16, ["-", "A", "B"], "D"),
        "VBAT.2": ("3.20", 17, ["-", "A", "B", "D"], None),
        "WDT.1": ("3.21", 17, ["-"], "A"),
        "ESD.1": ("4.1", 18, ["-"], "A"),
        "Note.1": ("5.1", 18, ["-", "A", "B", "D"], None),
        "Note.2": ("5.2", 18, ["B"], "D"),
        "Note.3": ("5.3", 18, ["D"], None),
    },
    "lpc2458": {
        "ADC.1": ("3.1", 5, ["B", "D"], None),
        "CAN.1": ("3.2", 6, ["B"], "D"),
        "Core.1": ("3.3", 7, ["B", "D"], None),
        "Ethernet.1": ("3.4", 8, ["B", "D"], None),
        "USB.1": ("3.5", 9, ["B", "D"], None),
        "VBAT.1": ("3.6", 9, ["B"], "D"),
        "VBAT.2": ("3.7", 10, ["B", "D"], None),
        "Note.1": ("5.1", 11, ["B", "D"], None),
        "Note.2": ("5.2", 11, ["D"], None),
    },
    "lpc2460": {
        "ADC.1": ("3.1", 5, ["B", "C", "D"], None),
        "Core.1": ("3.2", 6, ["B", "C", "D"], None),
        "CAN.1": ("3.3", 7, ["B"], "C"),
        "Ethernet.1": ("3.4", 7, ["B", "C", "D"], None),
        "USB.1": ("3.5", 8, ["B", "C", "D"], None),
        "VBAT.1": ("3.6", 8, ["B"], "C"),
        "VBAT.2": ("3.7", 9, ["B", "C", "D"], None),
        "IRC.1": ("4.1", 10, ["C"], "D"),
        "IRC.2": ("4.2", 11, ["D"], None),
        "Note.1": ("5.1", 11, ["B", "C", "D"], None),
        "Note.2": ("5.2", 11, ["D"], None),
    },
    "lpc2420": {
        "ADC.1": ("3.1", 5, ["C", "D"], None),
        "Core.1": ("3.2", 6, ["C", "D"], None),
        "USB.1": ("3.3", 7, ["C", "D"], None),
        "VBAT.1": ("3.4", 7, ["C", "D"], None),
        "IRC.1": ("4.1", 8, ["C"], "D"),
        "IRC.2": ("4.2", 9, ["D"], None),
        "Note.1": ("5.1", 9, ["C", "D"], None),
        "Note.2": ("5.2", 9, ["D"], None),
    },
    "lpc3240": {
        "DMA.1": ("3.1", 5, ["-", "A"], None),
        "NOR.1": ("3.2", 7, ["-", "A"], None),
        "Ethernet.1": ("3.3", 8, ["-", "A"], None),
        "DDR.2": ("3.4", 8, ["-", "A"], None),
        "DDR.1": ("3.5", 11, ["-", "A"], None),
        "RTC.1": ("3.6", 12, ["-", "A"], None),
        "INT.1": ("3.7", 12, ["-"], "A"),
        "MCPWM.1": ("3.8", 13, ["-", "A"], None),
        "HSUART.1": ("3.9", 14, ["-", "A"], None),
        "USB.1": ("3.10", 15, ["-", "A"], None),
        "ESD.1": ("4.1", 15, ["-"], "A"),
    },
    "lpc3230": {
        "DMA.1": ("3.1", 5, ["-", "A"], None),
        "NOR.1": ("3.2", 7, ["-", "A"], None),
        "DDR.2": ("3.3", 8, ["-", "A"], None),
        "DDR.1": ("3.4", 11, ["-", "A"], None),
        "LCD.1": ("3.5", 11, ["-"], "A"),
        "RTC.1": ("3.6", 12, ["-", "A"], None),
        "INT.1": ("3.7", 12, ["-"], "A"),
        "MCPWM.1": ("3.8", 13, ["-", "A"], None),
        "HSUART.1": ("3.9", 14, ["-", "A"], None),
        "USB.1": ("3.10", 15, ["-", "A"], None),
        "ESD.1": ("4.1", 15, ["-"], "A"),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc2377": ("ES_LPC2377", "6.1", "2012-07-01", ["LPC2377"]),
    "lpc2387": ("ES_LPC2387", "7.1", "2012-07-01", ["LPC2387"]),
    "lpc2458": ("ES_LPC2458", "6.1", "2012-07-01", ["LPC2458"]),
    "lpc2460": ("ES_LPC2460", "9.1", "2012-07-01", ["LPC2460"]),
    "lpc2420": ("ES_LPC2420", "7.1", "2012-07-01", ["LPC2420"]),
    "lpc3240": ("ES_LPC3240", "9", "2011-06-01", ["LPC3240"]),
    "lpc3230": ("ES_LPC3230", "9", "2011-06-01", ["LPC3230"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# (family, vendor_ref) of the entries tagged date-code
DATE_CODE = {("lpc2387", "Note.2"), ("lpc2460", "IRC.2"), ("lpc2420", "IRC.2")}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc2377": ["A", "B", "D"],
    "lpc2387": ["-", "A", "B", "D"],
    "lpc2458": ["B", "D"],
    "lpc2460": ["B", "C", "D"],
    "lpc2420": ["C", "D"],
    "lpc3240": ["-", "A"],
    "lpc3230": ["-", "A"],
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
        ("LPC2377FBD144", "A", 9),
        ("LPC2377FBD144", "D", 6),
        ("LPC2387FBD100", "-", 23),
        ("LPC2387FBD100", "D", 7),
        ("LPC2458FET180", "B", 8),
        ("LPC2458FET180", "D", 7),
        ("LPC2460FBD208", "C", 7),
        ("LPC2420FET208", "D", 7),
        ("LPC3240FET296", "A", 9),
        ("LPC3230FET296", "-", 11),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
