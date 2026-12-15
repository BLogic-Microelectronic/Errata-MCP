"""The shipped LPC15xx, LPC175x and LPC407x/8x data (reference-only, NXP ES_LPC15XX, ES_LPC175X and ES_LPC407X_8X)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc15xx").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and section headings of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc15xx": {
        "USB.1": ("3.1", 5, ["A"], None),
        "I2C_ROM.1": ("3.2", 6, ["A"], None),
        "UART.1": ("3.3", 7, ["A"], None),
        "DPD.1": ("3.4", 9, ["A"], None),
        "RTC.1": ("3.5", 10, ["A"], None),
        "USB_ROM.1": ("3.6", 11, ["A"], None),
        "USB_ROM.2": ("3.7", 12, ["A"], None),
    },
    "lpc175x": {
        "ADC.1": ("3.1", 7, ["-", "A"], "C"),
        "ADC.2": ("3.2", 8, ["-", "A", "C"], None),
        "ADC.3": ("3.3", 9, ["-", "A", "C"], None),
        "Ethernet.1": ("3.4", 10, ["-", "A", "C"], None),
        "Ethernet.2": ("3.5", 11, ["-", "A"], "C"),
        "GPIO.1": ("3.6", 12, ["-", "A", "C"], None),
        "GPIO.2": ("3.7", 13, ["-", "A"], "C"),
        "I2C.1": ("3.8", 13, ["-", "A", "C"], None),
        "I2S.1": ("3.9", 14, ["-", "A"], "C"),
        "IBAT.1": ("3.10", 15, ["-", "A", "C"], None),
        "MCPWM.1": ("3.11", 16, ["-"], "A"),
        "PCLKSELx.1": ("3.12", 17, ["-", "A", "C"], None),
        "PLL0.1": ("3.13", 18, ["-", "A"], "C"),
        "PWM.1": ("3.14", 19, ["-", "A", "C"], None),
        "RTC.1": ("3.15", 19, ["-"], "A"),
        "USB.1": ("3.16", 20, ["-", "A"], "C"),
        "VDD(REG)(3V3).1": ("3.17", 20, ["-"], "A"),
        "Note.1": ("5.1", 21, ["-"], "A"),
        "Note.2": ("5.2", 21, ["-", "A", "C"], None),
        "Note.3": ("5.3", 21, ["-", "A", "C"], None),
    },
    "lpc407x8x": {
        "ETHERNET.1": ("3.1", 5, ["-"], None),
        "I2C.1": ("3.2", 6, ["-"], None),
        "IBAT.1": ("3.3", 7, ["-"], None),
        "Note.1": ("5.1", 8, ["-"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc15xx": (
        "ES_LPC15XX",
        "2.4",
        "2018-03-07",
        ["LPC1549", "LPC1548", "LPC1547", "LPC1519", "LPC1518", "LPC1517"],
    ),
    "lpc175x": (
        "ES_LPC175X",
        "8.7",
        "2022-01-11",
        ["LPC1759", "LPC1758", "LPC1756", "LPC1754", "LPC1752", "LPC1751"],
    ),
    "lpc407x8x": (
        "ES_LPC407X_8X",
        "2.1",
        "2022-01-11",
        ["LPC4088", "LPC4078", "LPC4076", "LPC4074", "LPC4072"],
    ),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {
    "lpc175x": {
        "Ethernet.1": ["LPC1758"],
        "Ethernet.2": ["LPC1758"],
        "I2S.1": ["LPC1759", "LPC1758", "LPC1756"],
        "USB.1": ["LPC1759", "LPC1758", "LPC1756", "LPC1754"],
        "Note.1": ["LPC1751"],
    }
}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# family: revision names in the revision map, oldest first
REVISIONS = {"lpc15xx": ["A"], "lpc175x": ["-", "A", "C"], "lpc407x8x": ["-"]}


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
    assert not m.unverified_fields


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC1549JBD64", "A", 7),
        ("LPC1758FBD80", "-", 19),
        ("LPC1758", "A", 16),
        ("LPC1758", "C", 10),
        ("LPC1751", "-", 16),
        ("LPC1751", "C", 9),
        ("LPC4088FET208", "-", 4),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
