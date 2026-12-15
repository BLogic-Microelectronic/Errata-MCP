"""Checks on the MSPM0H3215/MSPM0H3216 data from TI SLAZ763 (data/ti/mspm0h)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import UnknownChipError, load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ763_FILE = DATA_DIR / "ti" / "mspm0h" / "errata-slaz763.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ763_FILE.is_file(), reason="SLAZ763 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz763_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ763"]
    assert len(recs) == 41  # functional advisory table of SLAZ763B
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 41
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("B", "2026-02-28")
    }
    assert all(list(r.affected_silicon_revisions) == ["A"] for r in recs)
    assert {"LFXT_ERR_03", "LFXT_ERR_04", "PMCU_ERR_13", "SWD_ERR_01"} <= set(refs)
    # Same number, different issue from SLAZ742's RST_ERR_01.
    assert "608 us" in refs["RST_ERR_01"].description_summary


def test_mspm0h_chip_and_revisions(real):
    chip = real.find_chip("MSPM0H3216")
    assert list(chip.part_numbers) == ["MSPM0H3215", "MSPM0H3216"]
    assert real.find_chip("MSPM0H3215").key == chip.key
    with pytest.raises(UnknownChipError):  # -Q1 parts are not in SLAZ763
        real.find_chip("MSPM0H3216-Q1")
    assert resolve_revision(real, chip, "1").name == "A"


def test_mspm0h_queries(real):
    tools = make_query_tools(real)
    dbg = tools["check_before_coding"](chip="MSPM0H3216", peripheral="swd")
    assert "ti-mspm0h-debug-swd-err-01" in {e["id"] for e in dbg["errata"]}
