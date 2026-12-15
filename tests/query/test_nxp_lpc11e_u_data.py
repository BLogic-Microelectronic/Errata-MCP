"""The shipped LPC11D14, LPC11E1x, LPC11E3x, LPC11E6x, LPC11U1x and LPC11U2x data (reference-only, NXP ES_LPC11D14, ES_LPC11E1X, ES_LPC11E3X, ES_LPC11E6X, ES_LPC11U1X and ES_LPC11U2X)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc11d14").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and section headings of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc11d14": {
        "ADC.1": ("3.1", 5, ["B"], None),
        "ADC.2": ("3.2", 6, ["B"], None),
        "I2C.1": ("3.3", 7, ["B"], None),
        "VDD.1": ("3.4", 8, ["B"], None),
        "Note.1": ("5.1", 8, ["B"], None),
    },
    "lpc11e1x": {
        "ADC.1": ("3.1", 5, ["B"], None),
        "I2C.1": ("3.2", 6, ["B"], None),
        "Note.1": ("5.1", 7, ["B"], None),
        "Note.2": ("5.2", 7, ["B"], None),
    },
    "lpc11e3x": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "I2C.1": ("3.2", 6, ["A"], None),
        "Note.1": ("5.1", 7, ["A"], None),
    },
    "lpc11e6x": {
        "UART.1": ("3.1", 3, ["A"], None),
        "ROM.1": ("3.2", 4, ["A"], None),
    },
    "lpc11u1x": {
        "ADC.1": ("3.1", 6, ["A", "B"], None),
        "I2C.1": ("3.2", 7, ["A", "B"], None),
        "IRC.1": ("3.3", 8, ["A"], "B"),
        "USART.1": ("3.4", 9, ["A"], "B"),
        "USART.2": ("3.5", 10, ["A"], "B"),
        "USB.1": ("3.6", 11, ["A"], "B"),
        "Note.1": ("5.1", 12, ["A", "B"], None),
        "Note.2": ("5.2", 12, ["A", "B"], None),
    },
    "lpc11u2x": {
        "ADC.1": ("3.1", 5, ["B"], None),
        "I2C.1": ("3.2", 6, ["B"], None),
        "USB_ROM.1": ("3.3", 6, ["B"], None),
        "USB_ROM.2": ("3.4", 10, ["B"], None),
        "USB_ROM.3": ("3.5", 11, ["B"], None),
        "Note.1": ("5.1", 13, ["B"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc11d14": ("ES_LPC11D14", "2", "2013-01-17", ["LPC11D14"]),
    "lpc11e1x": (
        "ES_LPC11E1X",
        "2",
        "2013-02-01",
        ["LPC11E11", "LPC11E12", "LPC11E13", "LPC11E14"],
    ),
    "lpc11e3x": (
        "ES_LPC11E3X",
        "1.2",
        "2014-09-17",
        ["LPC11E35", "LPC11E36", "LPC11E37"],
    ),
    "lpc11e6x": ("ES_LPC11E6X", "1.2", "2024-01-19", ["LPC11E67", "LPC11E68"]),
    "lpc11u1x": (
        "ES_LPC11U1X",
        "3.1",
        "2013-09-30",
        ["LPC11U12", "LPC11U13", "LPC11U14"],
    ),
    "lpc11u2x": ("ES_LPC11U2X", "3.2", "2018-03-07", ["LPC11U23", "LPC11U24"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {"lpc11e1x": {"Note.2": ["LPC11E14"]}}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc11d14": ["B"],
    "lpc11e1x": ["B"],
    "lpc11e3x": ["A"],
    "lpc11e6x": ["A"],
    "lpc11u1x": ["A", "B"],
    "lpc11u2x": ["B"],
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
        ("LPC11D14FBD100", "B", 5),
        ("LPC11E14", "B", 4),
        ("LPC11E12FBD48", "B", 3),
        ("LPC11E37HFBD64", "A", 3),
        ("LPC11E68JBD100", "A", 2),
        ("LPC11U14FBD48", "A", 8),
        ("LPC11U14", "B", 4),
        ("LPC11U24FBD48", "B", 6),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
