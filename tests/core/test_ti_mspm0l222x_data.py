"""Checks on the MSPM0L222x/MSPM0L122x data from TI SLAZ755
(data/ti/mspm0l222x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ755_FILE = DATA_DIR / "ti" / "mspm0l222x" / "errata-slaz755.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ755_FILE.is_file(), reason="SLAZ755 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz755_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ755"]
    assert len(recs) == 75  # functional table of SLAZ755D, I2C_ERR_01 left out
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 75
    assert "I2C_ERR_01" not in refs
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("D", "2026-07-30")
    }
    # Table 1 of SLAZ755D marks these four for Rev A only.
    rev_a_only = {"ADC_ERR_06", "LCD_ERR_01", "LFSS_ERR_01", "LFSS_ERR_02"}
    for ref, r in refs.items():
        if ref in rev_a_only:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "B"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "B"]
        assert "affected_silicon_revisions" not in r.unverified_fields
    assert refs["SYSCTL_ERR_04"].workaround.status == "none"


def test_mspm0l222x_chip_and_revisions(real):
    chip = real.find_chip("MSPM0L2228")
    assert list(chip.part_numbers) == ["MSPM0L222x", "MSPM0L122x"]
    assert real.find_chip("MSPM0L1227-Q1").key == chip.key
    # MSPM0L1306 stays with the SLAZ741 group.
    assert real.find_chip("MSPM0L1306").key != chip.key
    assert resolve_revision(real, chip, "0x1").name == "B"


def test_mspm0l222x_queries(real):
    tools = make_query_tools(real)
    lcd = tools["check_before_coding"](chip="MSPM0L2228", peripheral="lcd")
    assert "ti-mspm0l222x-lcd-lcd-err-01" in {e["id"] for e in lcd["errata"]}
