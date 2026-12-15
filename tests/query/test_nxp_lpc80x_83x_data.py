"""The shipped LPC802, LPC81xM, LPC82x and LPC83x data (reference-only).

From NXP errata sheets ES_LPC802 Rev. 1.5, ES_LPC81XM Rev. 3.2, ES_LPC82X
Rev. 1.4 and ES_LPC83X Rev. 1.2: every entry of their summary tables, with the
revisions each lists, the fix the sections name (else the first later revision
not listed) and the section and contents-list page.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc82x").is_dir(), reason="shipped data not present"
)

AB = ["1A", "1B"]
# family: {vendor_ref: (section, page, affected, fixed in)}
EXPECTED = {
    "lpc802": {
        "DPD.1": ("3.1", 5, ["0A", "1A"], "1B"),
        "VDD.1": ("4.1", 5, ["0A", "1A", "1B", "1C"], "1D"),
    },
    "lpc81x": {
        "CMP.1": ("3.1", 5, ["1A", "2A"], "4C"),
        "DPD.1": ("3.2", 5, ["1A", "2A"], "4C"),
        "FLASHCFG.1": ("3.3", 6, ["1A", "2A"], "4C"),
        "I2C.1": ("3.4", 7, ["1A", "2A"], "4C"),
        "PD.1": ("3.5", 8, ["1A", "2A"], "4C"),
        "SYSOSC.1": ("3.6", 9, ["1A", "2A", "4C"], None),
        "VDD.1": ("3.7", 9, ["1A", "2A", "4C"], None),
    },
    "lpc82x": {
        "DPD.2": ("3.1", 4, AB, None),
        "SYSOSC.2": ("3.2", 5, AB, None),
        "UART.1": ("3.3", 5, AB, None),
        "CMP.1": ("3.4", 7, AB, None),
        "VDD.1": ("3.5", 7, AB, None),
        "BOD.1": ("5.1", 8, ["1A"], "1B"),
    },
    "lpc83x": {
        "DPD.2": ("3.1", 4, AB, None),
        "SYSOSC.2": ("3.2", 5, AB, None),
        "UART.1": ("3.3", 5, AB, None),
        "VDD.1": ("3.4", 7, AB, None),
        "BOD.1": ("5.1", 8, ["1A"], "1B"),
    },
}
# family: (document, revision, date, parts)
SOURCE = {
    "lpc802": ("ES_LPC802", "1.5", "2019-09-25", ["LPC802"]),
    "lpc81x": ("ES_LPC81XM", "3.2", "2018-04-03", ["LPC810", "LPC811", "LPC812"]),
    "lpc82x": ("ES_LPC82X", "1.4", "2022-04-13", ["LPC824", "LPC822"]),
    "lpc83x": ("ES_LPC83X", "1.2", "2022-04-13", ["LPC834", "LPC832"]),
}
# Narrowed parts and unverified fields, with the reason in the README.
PARTS = {("lpc81x", "CMP.1"): ["LPC810"]}
UNVERIFIED = {
    ("lpc82x", "SYSOSC.2"): ("vendor_ref",),
    ("lpc83x", "SYSOSC.2"): ("vendor_ref",),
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
        if r.vendor != "nxp" or r.family != family:
            continue
        assert r.vendor_ref not in got
        assert r.reference_only
        assert list(r.part_numbers) == PARTS.get((family, r.vendor_ref), parts)
        assert tuple(r.unverified_fields) == UNVERIFIED.get((family, r.vendor_ref), ())
        assert r.source.document_id == doc
        assert r.source.document_revision == rev
        assert str(r.source.date) == date
        assert r.source.url == f"https://www.nxp.com/docs/en/errata/{doc}.pdf"
        got[r.vendor_ref] = (
            r.source.section,
            r.source.page,
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED[family]


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC802M001JDH20", "0A", 2),
        ("LPC802UK", "1B", 1),
        ("LPC802", "1D", 0),
        ("LPC810M021FN8", "1A", 7),
        ("LPC812M101JDH20", "2A", 6),
        ("LPC811", "4C", 2),
        ("LPC824M201JHI33", "1A", 6),
        ("LPC822", "1B", 5),
        ("LPC834M101FHI33", "1A", 5),
        ("LPC832", "1B", 4),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
