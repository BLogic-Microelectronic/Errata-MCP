"""The shipped LPC84x and LPC804 data (reference-only, NXP ES_LPC84X and ES_LPC804)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc804").is_dir(), reason="shipped data not present"
)

# family: {vendor_ref: (section, page, affected, fixed in)}; ES_LPC84X Rev. 1.3
# Table 2 and ES_LPC804 Rev. 1.3 Tables 2 and 3 (fixed in from sections 3.1
# and 4.1).
EXPECTED = {
    "lpc84x": {"ROM.1": ("3.1", 6, ["1A"], None)},
    "lpc804": {
        "DPD.1": ("3.1", 6, ["1A"], "1B"),
        "VDD.1": ("4.1", 6, ["1A", "1B"], "1C"),
    },
}
SOURCE = {
    "lpc84x": ("ES_LPC84X", "2019-11-05", ["LPC845", "LPC844"]),
    "lpc804": ("ES_LPC804", "2019-12-12", ["LPC804"]),
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.mark.parametrize("family", sorted(EXPECTED))
def test_every_entry_once_with_its_facts(dataset, family):
    doc, date, parts = SOURCE[family]
    got = {}
    for r in dataset.records:
        if r.family != family:
            continue
        assert r.vendor_ref not in got
        assert r.reference_only
        assert list(r.part_numbers) == parts
        assert r.source.document_id == doc
        assert r.source.document_revision == "1.3"
        assert str(r.source.date) == date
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
        ("LPC845", "1A", 1),
        ("LPC844M201JBD64", "1A", 1),
        ("LPC804", "1A", 2),
        ("LPC804M101JDH20", "1B", 1),
        ("LPC804", "1C", 0),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
