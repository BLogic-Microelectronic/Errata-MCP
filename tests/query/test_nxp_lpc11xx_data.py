"""The shipped LPC1110/11/12/14, LPC111x, LPC111xLV, LPC112x, LPC11Axx and LPC11Cxx data (reference-only, NXP ES_LPC1110_11_12_14, ES_LPC111X, ES_LPC111XLV_LPC11XXLVUK, ES_LPC1125, ES_LPC11AXX and ES_LPC11CXX)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc1110").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and section headings of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc1110": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "ADC.2": ("3.2", 6, ["A"], None),
        "I2C.1": ("3.3", 7, ["A"], None),
        "VDD.1": ("3.4", 8, ["A"], None),
        "Note.1": ("5.1", 8, ["A"], None),
    },
    "lpc111x": {
        "ADC.1": ("3.1", 3, ["A", "B", "C"], None),
        "ADC.2": ("3.2", 4, ["A", "B", "C"], None),
        "I2C.1": ("3.3", 4, ["A", "B", "C"], None),
        "VDD.1": ("3.4", 5, ["A", "B", "C"], None),
        "ROM.1": ("3.5", 6, ["A", "B", "C"], None),
        "Note.1": ("5.1", 7, ["A", "B", "C"], None),
    },
    "lpc111xlv": {
        "I2C.1": ("3.1", 5, ["A"], None),
    },
    "lpc112x": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "ADC.2": ("3.2", 6, ["A"], None),
        "I2C.1": ("3.3", 6, ["A"], None),
        "DPD.1": ("3.4", 7, ["A"], None),
        "Note.1": ("5.1", 8, ["A"], None),
    },
    "lpc11axx": {
        "I2C.1": ("3.1", 5, ["A", "B"], None),
        "UVLO.1": ("3.2", 6, ["A", "B"], None),
        "Note.1": ("5.1", 7, ["A", "B"], None),
        "Note.2": ("5.2", 7, ["A"], "B"),
    },
    "lpc11cxx": {
        "ADC.1": ("3.1", 5, ["A"], None),
        "ADC.2": ("3.2", 6, ["A"], None),
        "I2C.1": ("3.3", 7, ["A"], None),
        "VDD.1": ("3.4", 8, ["A"], None),
        "VDD.2": ("3.5", 9, ["A"], None),
        "Note.1": ("5.1", 10, ["A"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc1110": (
        "ES_LPC1110_11_12_14",
        "2",
        "2013-01-16",
        [
            "LPC1110",
            "LPC1111FDH20",
            "LPC1112FD20",
            "LPC1112FDH20",
            "LPC1112FDH28",
            "LPC1114FDH28",
            "LPC1114FN28",
        ],
    ),
    "lpc111x": (
        "ES_LPC111X",
        "6.1",
        "2024-01-15",
        ["LPC1111", "LPC1112", "LPC1113", "LPC1114", "LPC1115"],
    ),
    "lpc111xlv": (
        "ES_LPC111XLV_LPC11XXLVUK",
        "2",
        "2013-01-17",
        ["LPC1112LV", "LPC1114LV"],
    ),
    "lpc112x": ("ES_LPC1125", "1", "2015-02-11", ["LPC1125", "LPC1124"]),
    "lpc11axx": (
        "ES_LPC11AXX",
        "2",
        "2013-01-15",
        ["LPC11A02", "LPC11A04", "LPC11A11", "LPC11A12", "LPC11A13", "LPC11A14"],
    ),
    "lpc11cxx": (
        "ES_LPC11CXX",
        "4.1",
        "2016-02-23",
        ["LPC11C12", "LPC11C14", "LPC11C22", "LPC11C24"],
    ),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {"lpc112x": {"Note.1": ["affected_silicon_revisions"]}}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc1110": ["A"],
    "lpc111x": ["A", "B", "C"],
    "lpc111xlv": ["A"],
    "lpc112x": ["A"],
    "lpc11axx": ["A", "B"],
    "lpc11cxx": ["A"],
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
        ("LPC1110", "A", 5),
        ("LPC1114FN28", "A", 5),
        ("LPC1114FBD48", "C", 6),
        ("LPC1112LVFHN24", "A", 1),
        ("LPC1125JBD48", "A", 5),
        ("LPC11A14", "B", 3),
        ("LPC11A02UK", "A", 4),
        ("LPC11C24FBD48", "A", 6),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
