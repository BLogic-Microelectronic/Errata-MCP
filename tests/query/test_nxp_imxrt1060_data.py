"""The shipped i.MX RT1060 data (reference-only, IMXRT1060CE_A and _B, undated)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "imxrt" / "errata-imxrt1060.yaml").is_file(),
    reason="shipped data not present",
)

# silicon revision: (document, revision, {erratum: page})
EXPECTED = {
    "A": (
        "IMXRT1060CE_A",
        "1.3",
        {
            "ERR050164": 2, "ERR050235": 2, "ERR050143": 3, "ERR011573": 3,
            "ERR011572": 4, "ERR006223": 5, "ERR006032": 5, "ERR009595": 7,
            "ERR005829": 8, "ERR050246": 9, "ERR009527": 10, "ERR011377": 10,
            "ERR050606": 10, "ERR050607": 11, "ERR050130": 11, "ERR050194": 11,
            "ERR050144": 12, "ERR050469": 12, "ERR011225": 12, "ERR050538": 12,
            "ERR050101": 13, "ERR010661": 13,
        },
    ),
    "B": (
        "IMXRT1060CE_B",
        "1.1",
        {
            "ERR050164": 2, "ERR050235": 2, "ERR050143": 3, "ERR011573": 3,
            "ERR011572": 4, "ERR006223": 5, "ERR009595": 5, "ERR005829": 6,
            "ERR050246": 7, "ERR009527": 8, "ERR011377": 9, "ERR050606": 9,
            "ERR050607": 9, "ERR050130": 10, "ERR050194": 10, "ERR050144": 10,
            "ERR050469": 10, "ERR011225": 11, "ERR050538": 11, "ERR010661": 11,
        },
    ),
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.mark.parametrize("rev", sorted(EXPECTED))
def test_every_erratum_once_with_its_page(dataset, rev):
    doc, doc_rev, pages = EXPECTED[rev]
    got = {}
    for r in dataset.records:
        if r.source.document_id != doc:
            continue
        assert r.reference_only and r.family == "imxrt"
        assert list(r.affected_silicon_revisions) == [rev]
        assert r.fixed_in_revision is None
        assert r.source.document_revision == doc_rev
        # The sheets print only a copyright year: undated (v0.4).
        assert r.source.date is None
        assert r.source.date_precision == "none"
        assert r.source.section == r.vendor_ref
        assert "part_numbers" in r.unverified_fields
        assert r.vendor_ref not in got
        got[r.vendor_ref] = r.source.page
    assert got == pages


@pytest.mark.parametrize("chip,revision,count", [
    ("MIMXRT1062DVL6A", "A", 22),
    ("MIMXRT1062DVL6B", "B", 20),
    ("MIMXRT1061CVL5B", None, 42),
])  # fmt: skip
def test_parts_find_their_errata(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count


def test_rt1060_and_rt1170_stay_apart(dataset):
    assert (
        dataset.find_chip("MIMXRT1062DVL6B").key
        != dataset.find_chip("MIMXRT1176DVMAA").key
    )


def test_undated_citation(tools):
    out = tools["get_errata"](
        chip="MIMXRT1062DVL6B", peripheral="can", silicon_revision="B"
    )
    assert out["count"] == 4
    assert all("undated" in e["source"] for e in out["errata"])
