"""The shipped MCX A data (reference-only, NXP mask set errata 0P25N and 0P29K)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "mcxa").is_dir(), reason="shipped data not present"
)

# mask set: (document, revision, date, {erratum: page})
EXPECTED = {
    "0P25N": (
        "MCXA174VLL_0P25N",
        "1.1",
        "2026-04-29",
        {
            "ERR050501": 3, "ERR050502": 3, "ERR051588": 3, "ERR051728": 3,
            "ERR051731": 4, "ERR051734": 5, "ERR052558": 5, "ERR053161": 5,
            "ERR053217": 6,
        },
    ),
    "0P29K": (
        "MCXA156VLL_0P29K",
        "3.0",
        "2026-11-11",
        {
            "ERR050501": 3, "ERR050502": 3, "ERR051588": 3, "ERR051605": 3,
            "ERR051727": 4, "ERR051728": 4, "ERR051729": 5, "ERR051731": 5,
            "ERR051732": 6, "ERR051733": 6, "ERR051734": 7, "ERR052403": 7,
            "ERR052438": 8, "ERR052558": 8, "ERR053147": 9,
        },
    ),
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.mark.parametrize("mask", sorted(EXPECTED))
def test_every_erratum_once_with_its_page(dataset, mask):
    doc, rev, date, pages = EXPECTED[mask]
    got = {}
    for r in dataset.records:
        if r.family != "mcxa" or r.source.document_id != doc:
            continue
        assert r.reference_only
        assert list(r.affected_silicon_revisions) == [mask]
        assert r.fixed_in_revision is None
        assert r.source.document_revision == rev
        assert str(r.source.date) == date
        assert r.source.section == r.vendor_ref
        assert r.vendor_ref not in got
        got[r.vendor_ref] = r.source.page
    assert got == pages


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("MCXA174VLL", "0P25N", 9),
        ("MCXA173VFM", None, 9),
        ("MCXA156VMP", "0P29K", 15),
        ("MCXA144VLL", None, 15),
        ("MCXA156VFT", None, 15),
    ],
)
def test_parts_find_their_mask_set(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
