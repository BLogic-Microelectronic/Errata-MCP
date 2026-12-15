"""Checks on the MSPM0G3x0x/MSPM0G1x0x data from TI SLAZ742 (data/ti/mspm0g)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ742_FILE = DATA_DIR / "ti" / "mspm0g" / "errata-slaz742.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ742_FILE.is_file(), reason="SLAZ742 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz742_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ742"]
    assert len(recs) == 87  # Table 1-1 advisories plus PMCU_ERR_06
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"[A-Z0-9]+(/[A-Z]+)?_ERR_\d\d", s) for s in sections)
    assert all(r.vendor_ref == r.source.section for r in recs)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("H", "2026-08-31")
    }
    by_ref = {r.vendor_ref: r for r in recs}
    assert by_ref["MATHACL_ERR_02"].peripheral == "mathacl"
    assert by_ref["VREF_ERR_02"].peripheral == "vrefbuf"
    assert by_ref["WWDT_ERR_01"].peripheral == "watchdog"
    assert by_ref["UART_ERR_11"].peripheral == "usart"
    assert list(by_ref["GPIO_ERR_03"].affected_silicon_revisions) == ["B", "C"]
    # The extracted Table 1-1 row for SYSPLL_ERR_01 could not be placed in
    # columns, and PMCU_ERR_06 is missing from the table.
    for ref in ("SYSPLL_ERR_01", "PMCU_ERR_06"):
        assert "affected_silicon_revisions" in by_ref[ref].unverified_fields
    assert list(by_ref["ADC_ERR_01"].affected_silicon_revisions) == ["B", "C", "D"]


def test_device_id_version(real):
    chip = real.find_chip("MSPM0G3507")
    assert list(chip.part_numbers) == ["MSPM0G3x0x", "MSPM0G1x0x"]
    assert [r.name for r in chip.revisions] == ["B", "C", "D"]
    assert resolve_revision(real, chip, "3").name == "D"
    assert resolve_revision(real, chip, "C").name == "C"
    assert real.find_chip("MSPM0G1505").key == chip.key


def test_mspm0g_queries(real):
    tools = make_query_tools(real)
    wd = tools["check_before_coding"](
        chip="MSPM0G3507", peripheral="wwdt", silicon_revision="1"
    )
    assert {e["id"] for e in wd["errata"]} == {
        "ti-mspm0g-watchdog-wwdt-err-01",
        "ti-mspm0g-watchdog-wwdt-err-02",
    }
    vref = tools["check_before_coding"](chip="MSPM0G3507", peripheral="vref")
    assert vref["count"] == 3
    gpio_d = tools["check_before_coding"](
        chip="MSPM0G3507", peripheral="gpio", silicon_revision="D"
    )
    assert "ti-mspm0g-gpio-gpio-err-03" not in {e["id"] for e in gpio_d["errata"]}
