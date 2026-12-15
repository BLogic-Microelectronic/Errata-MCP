"""The shipped MCX N data (reference-only, NXP mask set errata 1P02G)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "mcxn").is_dir(), reason="shipped data not present"
)

# erratum: page where its entry starts (MCXNx4x_1P02G Rev. 2.0)
PAGES = {
    "ERR051713": 4, "ERR052241": 4, "ERR051051": 4, "ERR050505": 5,
    "ERR050501": 6, "ERR052278": 6, "ERR050502": 6, "ERR050500": 7,
    "ERR050503": 7, "ERR050504": 7, "ERR050875": 8, "ERR051704": 8,
    "ERR051703": 9, "ERR051204": 10, "ERR051993": 10, "ERR052651": 11,
    "ERR052650": 11, "ERR052558": 12, "ERR052122": 12, "ERR051617": 12,
    "ERR051588": 12, "ERR051629": 13, "ERR051705": 13, "ERR051374": 13,
    "ERR051989": 14, "ERR051689": 14, "ERR052476": 15, "ERR051998": 15,
    "ERR052108": 15, "ERR052451": 16, "ERR051421": 16, "ERR051379": 16,
    "ERR050432": 17,
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def test_every_erratum_once_with_its_page(dataset):
    got = {}
    for r in dataset.records:
        if r.family != "mcxn":
            continue
        assert r.reference_only
        assert r.source.document_id == "MCXNx4x_1P02G"
        assert (r.source.document_revision, str(r.source.date)) == ("2.0", "2025-01-23")
        assert list(r.affected_silicon_revisions) == ["1P02G"]
        assert r.fixed_in_revision is None
        assert r.source.section == r.vendor_ref
        assert r.vendor_ref not in got
        got[r.vendor_ref] = r.source.page
    assert got == PAGES


@pytest.mark.parametrize("chip", ["MCXN947VDFT", "MCXN546VKLT"])
def test_parts_find_their_mask_set(dataset, chip):
    out = make_core_tools(dataset)["get_errata"](chip=chip, silicon_revision="1P02G")
    assert out["count"] == 33
