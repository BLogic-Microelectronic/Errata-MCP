"""The shipped LPC2131, LPC2136, LPC2102, LPC2103, 104/00 Erratasheet, LPC2210, LPC2220 data (reference-only, NXP ES_LPC2131, ES_LPC2136, ES_LPC2102, ES_LPC2103, ES_LPC2104_2104_00, ES_LPC2210, ES_LPC2220)."""

from __future__ import annotations

from pathlib import Path

import pytest
from errata_guard.core import load_dataset
from errata_guard.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc2131").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}, from the summary
# tables and the contents list of each sheet; fixed in is the first later
# revision a row does not list.
EXPECTED = {
    "lpc2131": {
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
    "lpc2136": {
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
    "lpc2102": {
        "Core.1": ("3.1", 4, ["-", "A", "B"], None),
        "MAM.1": ("3.2", 5, ["-"], "A"),
        "MAM.2": ("3.3", 5, ["-", "A"], "B"),
        "SPI.1": ("3.4", 6, ["-"], "A"),
        "SSP.1": ("3.5", 7, ["-", "A", "B"], None),
        "Timer.1": ("3.6", 8, ["-"], "A"),
        "Vdd.1": ("3.7", 9, ["-"], "A"),
        "I2C1.1": ("3.8", 9, ["-"], "A"),
        "ADC.1": ("3.9", 10, ["-", "A", "B"], None),
        "ESD.1": ("4.1", 11, ["-"], "A"),
        "VBAT.1": ("4.2", 11, ["-"], "A"),
    },
    "lpc2103": {
        "Core.1": ("3.1", 4, ["-", "A", "B"], None),
        "MAM.1": ("3.2", 5, ["-"], "A"),
        "MAM.2": ("3.3", 5, ["-", "A"], "B"),
        "SPI.1": ("3.4", 6, ["-"], "A"),
        "SSP.1": ("3.5", 7, ["-", "A", "B"], None),
        "Timer.1": ("3.6", 8, ["-"], "A"),
        "Vdd.1": ("3.7", 9, ["-"], "A"),
        "I2C1.1": ("3.8", 9, ["-"], "A"),
        "ADC.1": ("3.9", 10, ["-", "A", "B"], None),
        "ESD.1": ("4.1", 11, ["-"], "A"),
        "VBAT.1": ("4.2", 11, ["-"], "A"),
    },
    "lpc2104": {
        "IAP.1": ("IAP.1", 6, ["A", "B", "C"], "D"),
        "SPI.1": ("SPI.1", 6, ["A", "B", "C", "D"], "E"),
        "SPI.2": ("SPI.2", 7, ["A", "B", "C", "D"], "E"),
        "VPBDIV.1": ("VPBDIV.1", 7, ["A", "B", "C", "D"], "E"),
        "CORE.1": ("CORE.1", 8, ["A", "B", "C", "D", "E"], None),
        "Timer.1": ("Timer.1", 7, ["A", "B", "C", "D"], "E"),
        "PWM.1": ("PWM.1", 8, ["A", "B", "C", "D"], "E"),
        "UART.1": ("UART.1", 9, ["A", "B", "C", "D"], "E"),
        "Reset.1": ("Reset.1", 10, ["A", "B", "C"], "D"),
        "Ipu.1": ("Ipu.1", 11, ["A", "B", "C", "D", "E"], None),
    },
    "lpc2210": {
        "ADC.1": ("3.1", 5, ["A"], "B"),
        "ADC.2": ("3.2", 5, ["A"], "B"),
        "ADC.3": ("3.3", 6, ["A"], "B"),
        "ADC.4": ("3.4", 6, ["A"], "B"),
        "ADC.5": ("3.5", 7, ["A"], "B"),
        "ADC.6": ("3.6", 7, ["A"], "B"),
        "SPI.1": ("3.7", 7, ["A", "B"], None),
        "SPI.2": ("3.8", 8, ["A"], "B"),
        "SSP.1": ("3.9", 8, ["B"], None),
        "EXTINT.1": ("3.10", 9, ["A"], "B"),
        "EXTINT.2": ("3.11", 9, ["A"], "B"),
        "CAP.1": ("3.12", 10, ["A"], "B"),
        "VPBDIV.1": ("3.13", 10, ["A"], "B"),
        "CORE.1": ("3.14", 10, ["A", "B"], None),
        "Timer.1": ("3.15", 12, ["A"], "B"),
        "PWM.1": ("3.16", 13, ["A"], "B"),
        "Timer.2": ("3.17", 13, ["B"], None),
        "Timer0.1": ("3.18", 14, ["A", "B"], None),
        "UART.1": ("3.19", 15, ["A"], "B"),
        "Reset.1": ("3.20", 16, ["A"], "B"),
        "ADC.7": ("3.21", 17, ["A", "B"], None),
        "VIH.1": ("4.1", 18, ["A"], "B"),
        "V3.1": ("4.2", 18, ["A"], "B"),
        "AINx.1": ("4.3", 19, ["A"], "B"),
        "Note.1": ("5.1", 19, ["A", "B"], None),
    },
    "lpc2220": {
        "CORE.1": ("3.1", 4, ["-", "B", "C"], None),
        "SPI.1": ("3.2", 5, ["-", "B"], "C"),
        "SSP.1": ("3.3", 6, ["-", "B", "C"], None),
        "Timer0.1": ("3.4", 6, ["-", "B"], "C"),
        "Timer.1": ("3.5", 7, ["-", "B", "C"], None),
        "ADC.1": ("3.6", 8, ["-", "B", "C"], None),
        "Note.1": ("5.1", 9, ["-", "B", "C"], None),
    },
}
# family: (document id, revision, date, part numbers)
SOURCE = {
    "lpc2131": ("ES_LPC2131", "2", "2011-03-01", ["LPC2131"]),
    "lpc2136": ("ES_LPC2136", "2", "2011-03-01", ["LPC2136"]),
    "lpc2102": ("ES_LPC2102", "2", "2011-03-01", ["LPC2102"]),
    "lpc2103": ("ES_LPC2103", "2", "2011-03-01", ["LPC2103"]),
    "lpc2104": ("ES_LPC2104_2104_00", "2.0", "2009-03-12", ["LPC2104"]),
    "lpc2210": ("ES_LPC2210", "3", "2011-04-01", ["LPC2210"]),
    "lpc2220": ("ES_LPC2220", "2", "2011-04-01", ["LPC2220"]),
}
# family: {vendor_ref: part numbers} where an entry names fewer parts
ONLY = {}
# family: {vendor_ref: unverified fields}
UNVERIFIED = {}
# (family, vendor_ref) of the entries tagged date-code
DATE_CODE = {("lpc2104", "IAP.1")}
# family: revision names in the revision map, oldest first
REVISIONS = {
    "lpc2131": ["-", "A", "B", "C", "D"],
    "lpc2136": ["-", "A", "B", "C", "D"],
    "lpc2102": ["-", "A", "B"],
    "lpc2103": ["-", "A", "B"],
    "lpc2104": ["A", "B", "C", "D", "E"],
    "lpc2210": ["A", "B"],
    "lpc2220": ["-", "B", "C"],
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
        ("LPC2131FBD64", "-", 18),
        ("LPC2131FBD64", "D", 10),
        ("LPC2136FBD64", "B", 17),
        ("LPC2102FBD48", "-", 11),
        ("LPC2103FBD48", "B", 3),
        ("LPC2104FBD48", "D", 8),
        ("LPC2104FBD48", "E", 2),
        ("LPC2210FBD144", "A", 23),
        ("LPC2210FBD144", "B", 7),
        ("LPC2220FBD144", "C", 5),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
