"""The shipped Kinetis K data (reference-only, NXP mask set errata 1N83J)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "kinetisk").is_dir(), reason="shipped data not present"
)

# Kinetis_K_1N83J Rev. 1 ("SEP 2017"): erratum -> page where its entry starts.
PAGES = {
    "e8992": 3, "e6990": 3, "e6939": 3, "e9004": 4, "e9005": 5, "e6940": 5,
    "e6933": 6, "e9265": 6, "e6749": 7, "e6573": 7, "e8010": 7, "e7950": 8,
    "e7993": 8, "e7735": 8, "e7914": 9, "e3981": 9, "e3982": 9, "e4627": 10,
    "e3983": 11, "e7534": 11, "e7028": 11, "e7027": 11, "e6472": 12,
    "e4647": 12, "e7090": 12, "e7029": 13, "e7031": 13, "e5704": 13,
    "e7091": 14, "e7092": 14, "e8807": 14, "e7919": 15, "e8101": 15,
    "e9646": 15,
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def test_every_erratum_once_with_its_page(dataset):
    got = {}
    for r in dataset.records:
        if r.family != "kinetisk":
            continue
        assert r.reference_only
        assert list(r.affected_silicon_revisions) == ["1N83J"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "Kinetis_K_1N83J"
        assert r.source.document_revision == "1"
        # The sheet prints "SEP 2017" and no day: a month-only date (v0.4).
        assert r.source.date == "2017-09"
        assert r.source.date_precision == "month"
        assert r.source.section == r.vendor_ref
        assert r.vendor_ref not in got
        got[r.vendor_ref] = r.source.page
    assert got == PAGES


@pytest.mark.parametrize(
    "chip,revision",
    [
        ("MK64FN1M0VLL12", "1N83J"),
        ("MK64FX512VMD12", None),
        ("MK63FN1M0VLQ12", None),
        ("MK24FN1M0CAJ12", "1N83J"),
    ],
)
def test_parts_find_the_mask_set(tools, chip, revision):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == 34


def test_uart_errata_are_filed_under_usart(tools):
    out = tools["get_errata"](chip="MK64FN1M0VLL12", peripheral="uart")
    assert out["count"] == 10
