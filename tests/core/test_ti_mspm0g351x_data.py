"""Checks on the MSPM0G351x/MSPM0G151x/MSPM0G3529 data from TI SLAZ758
(data/ti/mspm0g351x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ758_FILE = DATA_DIR / "ti" / "mspm0g351x" / "errata-slaz758.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ758_FILE.is_file(), reason="SLAZ758 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz758_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ758"]
    assert len(recs) == 71  # Table 1-1 of SLAZ758E plus the debug-only GPIO_ERR_03
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 71
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("E", "2026-07-28")
    }
    assert "UART_ERR_02" not in refs  # listed without marks for this device
    assert list(refs["SRAM_ERR_03"].affected_silicon_revisions) == ["A"]
    # Table 1-1 of SLAZ758E marks these four for fewer than all three revisions.
    table = {
        "ADC_ERR_10": (["A", "C"], "D"),
        "PMCU_ERR_10": (["A"], "C"),
        "RTC_ERR_01": (["C", "D"], None),
        "SYSPLL_ERR_01": (["A", "C"], "D"),
    }
    for ref, (revs, fixed) in table.items():
        assert list(refs[ref].affected_silicon_revisions) == revs
        assert refs[ref].fixed_in_revision == fixed
    assert not any("affected_silicon_revisions" in r.unverified_fields for r in recs)
    others = [r for r in recs if r.vendor_ref not in {"SRAM_ERR_03", *table}]
    assert all(list(r.affected_silicon_revisions) == ["A", "C", "D"] for r in others)
    assert refs["AES_ERR_02"].peripheral == "crypto"


def test_mspm0g351x_chip_and_revisions(real):
    chip = real.find_chip("MSPM0G3519")
    assert list(chip.part_numbers) == ["MSPM0G351x", "MSPM0G151x", "MSPM0G3529"]
    assert real.find_chip("MSPM0G1519").key == chip.key
    assert real.find_chip("MSPM0G3529").key == chip.key
    # MSPM0G3507 stays with the SLAZ742 group.
    assert real.find_chip("MSPM0G3507").key != chip.key
    assert [r.name for r in chip.revisions] == ["A", "C", "D"]
    assert real.resolve_revision(chip, "0") is None  # A and C share 0
    assert resolve_revision(real, chip, "1").name == "D"


def test_mspm0g351x_queries(real):
    tools = make_query_tools(real)
    aes = tools["check_before_coding"](chip="MSPM0G3519", peripheral="aes")
    assert {e["id"] for e in aes["errata"]} == {
        "ti-mspm0g351x-crypto-aes-err-01",
        "ti-mspm0g351x-crypto-aes-err-02",
        "ti-mspm0g351x-crypto-keystore-err-01",
    }
    ram_a = tools["check_before_coding"](
        chip="MSPM0G3519", peripheral="ram", silicon_revision="A"
    )
    ram_d = tools["check_before_coding"](
        chip="MSPM0G3519", peripheral="ram", silicon_revision="D"
    )
    assert ram_a["count"] == ram_d["count"] + 1
