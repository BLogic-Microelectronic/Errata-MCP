"""Checks on the MSPM0C110x/MSPS003Fx data from TI SLAZ753 (data/ti/mspm0c)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ753_FILE = DATA_DIR / "ti" / "mspm0c" / "errata-slaz753.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ753_FILE.is_file(), reason="SLAZ753 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz753_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ753"]
    assert len(recs) == 55  # functional advisory table of SLAZ753D
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 55
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("D", "2026-07-30")
    }
    assert {"ADC_ERR_09", "CLK_ERR_02", "GPIO_ERR_09", "SYSCTL_ERR_07"} <= set(refs)
    assert all(list(r.affected_silicon_revisions) == ["B", "C", "D"] for r in recs)
    assert "affected_silicon_revisions" in refs["GPIO_ERR_03"].unverified_fields


def test_mspm0c_chip_and_revisions(real):
    chip = real.find_chip("MSPM0C1104")
    assert list(chip.part_numbers) == ["MSPM0C110x", "MSPS003Fx"]
    assert real.find_chip("MSPS003F4").key == chip.key
    assert resolve_revision(real, chip, "0x3").name == "D"
    assert resolve_revision(real, chip, "B").name == "B"


def test_mspm0c_queries(real):
    tools = make_query_tools(real)
    adc = tools["check_before_coding"](chip="MSPM0C1104", peripheral="adc")
    assert {e["id"] for e in adc["errata"]} == {
        "ti-mspm0c-adc-adc-err-05",
        "ti-mspm0c-adc-adc-err-09",
    }
