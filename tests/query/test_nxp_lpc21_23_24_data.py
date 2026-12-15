"""The shipped LPC2132, LPC2114/24, LPC2194, LPC2364/66/68 and LPC2470/78 data
(reference-only, NXP ES_LPC2132, ES_LPC2114_24_00, ES_LPC2194_00, ES_LPC2364_66_68, ES_LPC2470_78)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc2132").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and the contents list of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc2132": {
        "Core.1": ("3.1", 5, ["-", "A", "B", "C", "D"], None),
        "Timer.1": ("3.2", 6, ["-", "A", "B"], "C"),
        "PWM.1": ("3.3", 7, ["-", "A", "B"], "C"),
        "Timer.2": ("3.4", 8, ["-", "A", "B", "C", "D"], None),
        "Power Down.1": ("3.5", 9, ["A"], "B"),
        "BOD.1": ("3.6", 10, ["-"], "A"),
        "UART.1": ("3.7", 11, ["-", "A", "B"], "C"),
        "MAM.1": ("3.8", 13, ["-", "A", "B"], "C"),
        "MAM.2": ("3.9", 13, ["-", "A", "B", "C", "D"], None),
        "SPI.1": ("3.10", 14, ["-", "A", "B"], "C"),
        "SSP.1": ("3.11", 15, ["-", "A", "B", "C", "D"], None),
        "DC/DC.1": ("3.12", 16, ["-", "A", "B", "C"], "D"),
        "WDT.1": ("3.13", 17, ["-", "A", "B", "C", "D"], None),
        "ADC.1": ("3.14", 18, ["-", "A", "B", "C", "D"], None),
        "ESD.1": ("4.1", 19, ["-", "A", "B"], "C"),
        "ESD.2": ("4.2", 19, ["-", "A", "B", "C", "D"], None),
        "Note.1": ("5.1", 20, ["-", "A", "B", "C", "D"], None),
        "Note.2": ("5.2", 20, ["-", "A", "B", "C", "D"], None),
        "Note.3": ("5.3", 20, ["-", "A", "B", "C", "D"], None),
    },
    "lpc2114": {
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
    "lpc2194": {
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
    "lpc2364": {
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
        "VBAT.1": ("3.18", 15, ["-", "A", "B"], "D"),
        "VBAT.2": ("3.19", 15, ["-", "A", "B", "D"], None),
        "WDT.1": ("3.20", 16, ["-"], "A"),
        "ESD.1": ("4.1", 17, ["-"], "A"),
        "Note.1": ("5.1", 17, ["-", "A", "B", "D"], None),
        "Note.2": ("5.2", 17, ["D"], None),
    },
    "lpc2470": {
        "ADC.1": ("3.1", 5, ["C", "D"], None),
        "Core.1": ("3.2", 6, ["C", "D"], None),
        "Ethernet.1": ("3.3", 7, ["C", "D"], None),
        "USB.1": ("3.4", 8, ["C", "D"], None),
        "VBAT.1": ("3.5", 9, ["C", "D"], None),
        "IRC.1": ("4.1", 10, ["C"], "D"),
        "IRC.2": ("4.2", 11, ["D"], None),
        "Note.1": ("5.1", 11, ["C", "D"], None),
        "Note.2": ("5.2", 11, ["D"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc2132": ("ES_LPC2132", "2", "2011-03-01", ["LPC2132"]),
    "lpc2114": ("ES_LPC2114_24_00", "3", "2011-04-01", ["LPC2114", "LPC2124"]),
    "lpc2194": ("ES_LPC2194_00", "3", "2011-04-01", ["LPC2194"]),
    "lpc2364": (
        "ES_LPC2364_66_68",
        "9.1",
        "2012-07-01",
        ["LPC2364", "LPC2366", "LPC2368"],
    ),
    "lpc2470": ("ES_LPC2470_78", "8.1", "2012-07-01", ["LPC2470", "LPC2478"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# (family, vendor_ref) of the entries tagged date-code
DATE_CODE = {("lpc2470", "IRC.2"), ("lpc2194", "IAP.1"), ("lpc2114", "IAP.1")}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc2132": ["-", "A", "B", "C", "D"],
    "lpc2114": ["A", "B"],
    "lpc2194": ["A", "B"],
    "lpc2364": ["-", "A", "B", "D"],
    "lpc2470": ["C", "D"],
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
        ("LPC2132FBD64", "-", 18),
        ("LPC2132FBD64", "D", 10),
        ("LPC2114FBD64", "A", 24),
        ("LPC2124FBD64", "B", 23),
        ("LPC2194HBD64", "B", 30),
        ("LPC2364FBD100", "-", 22),
        ("LPC2366FBD100", "B", 8),
        ("LPC2368FBD100", "D", 6),
        ("LPC2470FBD208", "C", 7),
        ("LPC2478FBD208", "D", 8),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
