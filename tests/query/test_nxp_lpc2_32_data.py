"""The shipped LPC214x, LPC2378/88, LPC2468, LPC2138 and LPC3250 data (reference-only, NXP ES_LPC214X, ES_LPC2378_88, ES_LPC2468, ES_LPC2138 and ES_LPC3250)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc214x").is_dir(), reason="shipped data not present"
)

ALL4 = ["-", "A", "B", "C"]
R23 = ["-", "A", "B", "D"]
ALL5 = ["-", "A", "B", "C", "D"]

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and the contents list of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc214x": {
        "Core.1": ("3.1", 5, ALL4, None),
        "MAM.1": ("3.2", 6, ["-"], "A"),
        "MAM.2": ("3.3", 6, ["-", "A"], "B"),
        "SPI.1": ("3.4", 7, ["-"], "A"),
        "SSP.1": ("3.5", 8, ALL4, None),
        "Timer.1": ("3.6", 9, ["-", "A"], "B"),
        "DC/DC.1": ("3.7", 10, ["-", "A"], "B"),
        "USB.1": ("3.8", 11, ["-"], "A"),
        "WDT.1": ("3.9", 12, ["-", "A"], "B"),
        "ADC.1": ("3.10", 13, ALL4, None),
        "ESD.1": ("4.1", 14, ["-"], "A"),
        "ESD.2": ("4.2", 14, ["-", "A"], "B"),
        "Note.1": ("5.1", 15, ALL4, None),
        "Note.2": ("5.2", 15, ["-", "A"], "B"),
        "Note.3": ("5.3", 15, ALL4, None),
    },
    "lpc2378": {
        "ADC.1": ("3.1", 5, ["-"], "A"),
        "ADC.2": ("3.2", 6, R23, None),
        "CAN.1": ("3.3", 6, ["-", "A", "B"], "D"),
        "Core.1": ("3.4", 7, R23, None),
        "Deep power-down.1": ("3.5", 8, ["-", "A", "B"], "D"),
        "EMC.1": ("3.6", 8, ["-"], "A"),
        "Ethernet.1": ("3.7", 8, ["-"], "A"),
        "Ethernet.2": ("3.8", 9, ["-"], "A"),
        "Ethernet.3": ("3.9", 10, ["-"], "A"),
        "Ethernet.4": ("3.10", 10, R23, None),
        "Flash.1": ("3.11", 11, ["-", "A"], "B"),
        "I2S.1": ("3.12", 11, ["-"], "A"),
        "MAM.1": ("3.13", 12, ["-", "A"], "B"),
        "PLL.1": ("3.14", 12, ["-"], "A"),
        "SRAM.1": ("3.15", 13, ["-"], "A"),
        "USB.1": ("3.16", 13, ["-"], "A"),
        "USB.2": ("3.17", 13, ["-"], "A"),
        "USB.3": ("3.18", 14, ["-"], "A"),
        "USB.4": ("3.19", 14, R23, None),
        "VBAT.1": ("3.20", 14, ["-", "A", "B"], "D"),
        "VBAT.2": ("3.21", 15, R23, None),
        "WDT.1": ("3.22", 15, ["-"], "A"),
        "ESD.1": ("4.1", 16, ["-"], "A"),
        "Note.1": ("5.1", 16, R23, None),
        "Note.2": ("5.2", 16, ["D"], None),
    },
    "lpc2468": {
        "ADC.1": ("3.1", 5, ["-"], "A"),
        "ADC.2": ("3.2", 6, R23, None),
        "CAN.1": ("3.3", 7, ["-", "A", "B"], "D"),
        "Core.1": ("3.4", 8, R23, None),
        "Ethernet.1": ("3.5", 9, ["-"], "A"),
        "Ethernet.2": ("3.6", 10, ["-"], "A"),
        "Ethernet.3": ("3.7", 10, ["-"], "A"),
        "Ethernet.4": ("3.8", 11, R23, None),
        "Flash.1": ("3.9", 12, ["-", "A"], "B"),
        "I2S.1": ("3.10", 12, ["-"], "A"),
        "MAM.1": ("3.11", 13, ["-", "A"], "B"),
        "PLL.1": ("3.12", 13, ["-"], "A"),
        "SRAM.1": ("3.13", 14, ["-"], "A"),
        "USB.1": ("3.14", 14, ["-"], "A"),
        "USB.2": ("3.15", 14, ["-"], "A"),
        "USB.3": ("3.16", 15, ["-"], "A"),
        "USB.4": ("3.17", 15, ["-"], "A"),
        "USB.5": ("3.18", 15, R23, None),
        "VBAT.1": ("3.19", 16, ["-", "A", "B"], "D"),
        "VBAT.2": ("3.20", 16, R23, None),
        "WDT.1": ("3.21", 17, ["-"], "A"),
        "ESD.1": ("4.1", 18, ["-"], "A"),
        "Note.1": ("5.1", 18, R23, None),
        "Note.2": ("5.2", 18, ["D"], None),
    },
    "lpc2138": {
        "Core.1": ("3.1", 5, ALL5, None),
        "Timer.1": ("3.2", 6, ["-", "A", "B"], "C"),
        "PWM.1": ("3.3", 7, ["-", "A", "B"], "C"),
        "Timer.2": ("3.4", 8, ALL5, None),
        "Power Down.1": ("3.5", 9, ["A"], "B"),
        "BOD.1": ("3.6", 10, ["-"], "A"),
        "UART.1": ("3.7", 11, ["-", "A", "B"], "C"),
        "MAM.1": ("3.8", 13, ["-", "A", "B"], "C"),
        "MAM.2": ("3.9", 13, ALL5, None),
        "SPI.1": ("3.10", 14, ["-", "A", "B"], "C"),
        "SSP.1": ("3.11", 15, ALL5, None),
        "DC/DC.1": ("3.12", 16, ["-", "A", "B", "C"], "D"),
        "WDT.1": ("3.13", 17, ALL5, None),
        "ADC.1": ("3.14", 18, ALL5, None),
        "ESD.1": ("4.1", 19, ["-", "A", "B"], "C"),
        "ESD.2": ("4.2", 19, ALL5, None),
        "Note.1": ("5.1", 20, ALL5, None),
        "Note.2": ("5.2", 20, ALL5, None),
        "Note.3": ("5.3", 20, ALL5, None),
    },
    "lpc3250": {
        "DMA.1": ("3.1", 5, ["-", "A"], None),
        "NOR.1": ("3.2", 7, ["-", "A"], None),
        "Ethernet.1": ("3.3", 8, ["-", "A"], None),
        "DDR.2": ("3.4", 8, ["-", "A"], None),
        "DDR.1": ("3.5", 11, ["-", "A"], None),
        "LCD.1": ("3.6", 11, ["-"], "A"),
        "RTC.1": ("3.7", 12, ["-", "A"], None),
        "INT.1": ("3.8", 12, ["-"], "A"),
        "MCPWM.1": ("3.9", 13, ["-", "A"], None),
        "HSUART.1": ("3.10", 14, ["-", "A"], None),
        "USB.1": ("3.11", 15, ["-", "A"], None),
        "ESD.1": ("4.1", 15, ["-"], "A"),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc214x": (
        "ES_LPC214X",
        "2.1",
        "2012-11-30",
        ["LPC2141", "LPC2142", "LPC2144", "LPC2146", "LPC2148"],
    ),
    "lpc2378": ("ES_LPC2378_88", "6.1", "2012-07-01", ["LPC2378", "LPC2388"]),
    "lpc2468": ("ES_LPC2468", "11.1", "2012-07-01", ["LPC2468"]),
    "lpc2138": ("ES_LPC2138", "2", "2011-03-01", ["LPC2138"]),
    "lpc3250": ("ES_LPC3250", "9", "2011-06-01", ["LPC3250"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {
    "lpc214x": {"Note.2": ["LPC2144"]},
    "lpc2378": {"USB.4": ["LPC2388"]},
}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc214x": ALL4,
    "lpc2378": R23,
    "lpc2468": R23,
    "lpc2138": ALL5,
    "lpc3250": ["-", "A"],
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
        assert not r.unverified_fields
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


def test_date_code_tag(dataset):
    tagged = {
        (r.family, r.vendor_ref)
        for r in dataset.records
        if r.family in EXPECTED and "date-code" in r.tags
    }
    assert tagged == {("lpc214x", "Note.2")}


def _count(family, revision, part):
    return sum(
        1
        for ref, (_, _, aff, _) in EXPECTED[family].items()
        if revision in aff and part in ONLY.get(family, {}).get(ref, [part])
    )


@pytest.mark.parametrize(
    "chip,family,revision,part",
    [
        ("LPC2148FBD64", "lpc214x", "-", "LPC2148"),
        ("LPC2148FBD64", "lpc214x", "C", "LPC2148"),
        ("LPC2144FBD64", "lpc214x", "A", "LPC2144"),
        ("LPC2378FBD144", "lpc2378", "-", "LPC2378"),
        ("LPC2388FBD144", "lpc2378", "D", "LPC2388"),
        ("LPC2378FBD144", "lpc2378", "D", "LPC2378"),
        ("LPC2468FET208", "lpc2468", "B", "LPC2468"),
        ("LPC2138FBD64", "lpc2138", "A", "LPC2138"),
        ("LPC2138FBD64", "lpc2138", "D", "LPC2138"),
        ("LPC3250FET296", "lpc3250", "A", "LPC3250"),
    ],
)
def test_revision_readings(tools, chip, family, revision, part):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == _count(family, revision, part)
