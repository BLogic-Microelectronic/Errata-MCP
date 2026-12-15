"""Checks on the MSPM0G321x/G320x/G121x/G120x data from TI SLAZ771 (data/ti/mspm0g321x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ771_FILE = DATA_DIR / "ti" / "mspm0g321x" / "errata-slaz771.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ771_FILE.is_file(), reason="SLAZ771 data absent"
)

# The notes say these no longer affect the device; one mark each in the table.
SINGLE = {
    "GPIO_ERR_05",
    "GPIO_ERR_06",
    "PMCU_ERR_13",
    "RST_ERR_01",
    "SYSCTL_ERR_01",
    "SYSCTL_ERR_05",
    "SYSCTL_ERR_06",
    "SYSPLL_ERR_01",
    "VREF_ERR_05",
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz771_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ771"]
    assert len(recs) == 50  # functional advisory table of SLAZ771A
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 50
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("A", "2026-10-05")
    }
    for ref, rec in refs.items():
        if ref in SINGLE:
            assert list(rec.affected_silicon_revisions) == ["A"], ref
            assert "affected_silicon_revisions" in rec.unverified_fields, ref
        else:
            assert list(rec.affected_silicon_revisions) == ["A", "B"], ref
    for ref in ("SYSOSC_ERR_01", "SYSOSC_ERR_04"):
        assert "affected_silicon_revisions" in refs[ref].unverified_fields


def test_mspm0g321x_chip_and_revisions(real):
    chip = real.find_chip("MSPM0G3218")
    assert list(chip.part_numbers) == [
        "MSPM0G321x",
        "MSPM0G320x",
        "MSPM0G121x",
        "MSPM0G120x",
    ]
    # MSPM0G320x and MSPM0G120x also fit the SLAZ742 patterns MSPM0G3x0x and
    # MSPM0G1x0x; the more specific SLAZ771 pattern wins.
    assert real.find_chip("MSPM0G3205").key == chip.key
    assert real.find_chip("MSPM0G1206").key == chip.key
    assert real.find_chip("MSPM0G3218-Q1").key == chip.key
    assert real.find_chip("MSPM0G3507").key != chip.key
    assert [r.name for r in chip.revisions] == ["A", "B"]
    assert real.resolve_revision(chip, "0") is None  # A and B share 0


def test_revision_b_leaves_out_single_mark_advisories(real):
    tools = make_query_tools(real)
    got = {
        e["vendor_ref"]
        for e in tools["check_before_coding"](
            chip="MSPM0G3218", peripheral="gpio", silicon_revision="B"
        )["errata"]
    }
    assert not {"GPIO_ERR_05", "GPIO_ERR_06"} & got
