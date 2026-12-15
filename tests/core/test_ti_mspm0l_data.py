"""Checks on the MSPM0L110x/MSPM0L13xx data from TI SLAZ741 (data/ti/mspm0l)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ741_FILE = DATA_DIR / "ti" / "mspm0l" / "errata-slaz741.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ741_FILE.is_file(), reason="SLAZ741 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz741_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ741"]
    assert len(recs) == 80  # functional advisory table of SLAZ741E
    refs = [r.vendor_ref for r in recs]
    assert len(set(refs)) == len(refs)
    assert all(re.fullmatch(r"[A-Z0-9]+(/[A-Z]+)?_ERR_\d\d", s) for s in refs)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("E", "2026-07-30")
    }
    by_ref = {r.vendor_ref: r for r in recs}
    for ref in ("ADC_ERR_04", "FLASH_ERR_04"):
        assert list(by_ref[ref].affected_silicon_revisions) == ["C"]
        assert by_ref[ref].fixed_in_revision == "D"
        assert "affected_silicon_revisions" in by_ref[ref].unverified_fields
    assert list(by_ref["SYSCTL_ERR_11"].affected_silicon_revisions) == ["C", "D"]
    assert by_ref["PMCU_ERR_01"].peripheral == "gpio"


def test_shared_version_value(real):
    chip = real.find_chip("MSPM0L1306")
    assert list(chip.part_numbers) == [
        "MSPM0L110x",
        "MSPM0L1303",
        "MSPM0L1304",
        "MSPM0L1305",
        "MSPM0L1306",
        "MSPM0L13xx",
    ]
    assert real.find_chip("MSPM0L1105").key == chip.key
    assert [r.name for r in chip.revisions] == ["C", "D"]
    # C and D both read 1, so the value alone is ambiguous.
    assert real.resolve_revision(chip, "1") is None
    assert resolve_revision(real, chip, "D").name == "D"


def test_mspm0l_queries(real):
    tools = make_query_tools(real)
    c = tools["check_before_coding"](
        chip="MSPM0L1306", peripheral="adc", silicon_revision="C"
    )
    d = tools["check_before_coding"](
        chip="MSPM0L1306", peripheral="adc", silicon_revision="D"
    )
    assert c["count"] == d["count"] + 1
    assert all(e["id"].startswith("ti-mspm0l-") for e in c["errata"])
