"""Checks on the CC2640R2F (SWRZ085A) data in data/ti."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
FILE = DATA_DIR / "ti" / "cc2640r2f" / "errata-swrz085.yaml"

pytestmark = pytest.mark.skipif(not FILE.is_file(), reason="CC2640R2F data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_cc2640r2f_document_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SWRZ085"]
    assert {r.vendor_ref for r in recs} == {f"Advisory {n:02d}" for n in range(1, 10)}
    for r in recs:
        assert (r.source.document_revision, str(r.source.date)) == ("A", "2020-01")
        assert r.source.section == r.vendor_ref
        assert list(r.affected_silicon_revisions) == ["F", "G"], r.id
        assert r.fixed_in_revision is None
        assert not r.unverified_fields, r.id


def test_cc2640r2f_chip_and_queries(real):
    chip = real.find_chip("CC2640R2FRGZ")
    assert [r.name for r in chip.revisions] == ["F", "G"]
    assert all(c.key != chip.key for c in real.find_chips("CC2640R2L"))
    tools = make_query_tools(real)
    spi = tools["check_before_coding"](
        chip="CC2640R2F", peripheral="spi", silicon_revision="G"
    )
    assert {e["id"] for e in spi["errata"]} == {
        "ti-cc2640r2f-spi-advisory-01",
        "ti-cc2640r2f-spi-advisory-02",
    }
