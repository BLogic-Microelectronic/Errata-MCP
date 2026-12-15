"""The shipped LPC11U3x, LPC11U6x, LPC122x, LPC1311/13, LPC131x/4x and LPC134x data (reference-only, NXP ES_LPC11U3X, ES_LPC11U6X, ES_LPC122X, ES_LPC1311_13, ES_LPC131X_4X and ES_LPC134X)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc11u3x").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and section headings of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc11u3x": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "I2C.1": ("3.2", 6, ["A"], None),
        "USB_ROM.1": ("3.3", 6, ["A"], None),
        "USB_ROM.2": ("3.4", 10, ["A"], None),
        "USB_ROM.3": ("3.5", 11, ["A"], None),
        "Note.1": ("5.1", 13, ["A"], None),
    },
    "lpc11u6x": {
        "USB_ROM.1": ("3.1", 3, ["A"], None),
        "USB_ROM.2": ("3.2", 5, ["A"], None),
        "USB_ROM.3": ("3.3", 7, ["A"], None),
        "USB_ROM.4": ("3.4", 8, ["A"], None),
        "USB.1": ("3.5", 9, ["A"], None),
        "UART.1": ("3.6", 9, ["A"], None),
        "ROM.1": ("3.7", 11, ["A"], None),
    },
    "lpc122x": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "ADC.2": ("3.2", 5, ["A"], None),
        "I2C.1": ("3.3", 6, ["A"], None),
        "RTC.1": ("3.4", 7, ["A"], None),
    },
    "lpc1311": {
        "ADC.1": ("3.1", 5, ["A"], "B"),
        "ADC.2": ("3.2", 6, ["A", "B"], None),
        "I2C.1": ("3.3", 6, ["A", "B"], None),
        "VDD.1": ("3.4", 7, ["A", "B"], None),
    },
    "lpc131x4x": {
        "ADC.1": ("3.1", 3, ["B"], None),
        "I2C.1": ("3.2", 3, ["B"], None),
        "USB_ROM.1": ("3.3", 4, ["B"], None),
        "USB_ROM.2": ("3.4", 6, ["B"], None),
        "CRP.1": ("3.5", 7, ["B"], None),
        "Note.1": ("5.1", 8, ["B"], None),
    },
    "lpc134x": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "ADC.2": ("3.2", 6, ["A"], None),
        "I2C.1": ("3.3", 7, ["A"], None),
        "ISP.1": ("3.4", 8, ["A"], None),
        "ISP.2": ("3.5", 9, ["A"], None),
        "USB.1": ("3.6", 10, ["A"], None),
        "VDD.1": ("3.7", 11, ["A"], None),
        "Note.1": ("5.1", 11, ["A"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc11u3x": (
        "ES_LPC11U3X",
        "3.2",
        "2018-03-07",
        ["LPC11U34", "LPC11U35", "LPC11U36", "LPC11U37"],
    ),
    "lpc11u6x": (
        "ES_LPC11U6X",
        "1.5",
        "2024-01-19",
        ["LPC11U66", "LPC11U67", "LPC11U68"],
    ),
    "lpc122x": (
        "ES_LPC122X",
        "1.3",
        "2013-09-13",
        ["LPC1224", "LPC1225", "LPC1226", "LPC1227"],
    ),
    "lpc1311": ("ES_LPC1311_13", "2.2", "2013-09-13", ["LPC1311", "LPC1313"]),
    "lpc131x4x": (
        "ES_LPC131X_4X",
        "2.2",
        "2026-03-15",
        ["LPC1315", "LPC1316", "LPC1317", "LPC1345", "LPC1346", "LPC1347"],
    ),
    "lpc134x": ("ES_LPC134X", "6.2", "2013-09-13", ["LPC1342", "LPC1343"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {"lpc131x4x": {"USB_ROM.1": ["LPC1345", "LPC1346", "LPC1347"]}}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc11u3x": ["A"],
    "lpc11u6x": ["A"],
    "lpc122x": ["A"],
    "lpc1311": ["A", "B"],
    "lpc131x4x": ["B"],
    "lpc134x": ["A"],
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
    assert not m.unverified_fields


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC11U37HFBD64", "A", 6),
        ("LPC11U68JBD100", "A", 7),
        ("LPC1227FBD64", "A", 4),
        ("LPC1313FBD48", "A", 4),
        ("LPC1313", "B", 3),
        ("LPC1347FBD48", "B", 6),
        ("LPC1317", "B", 5),
        ("LPC1343FHN33", "A", 8),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
