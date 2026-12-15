"""Checks on the AM13E230x data from TI SLAZ778 (data/ti/am13e230x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ778_FILE = DATA_DIR / "ti" / "am13e230x" / "errata-slaz778.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ778_FILE.is_file(), reason="SLAZ778 data absent"
)

# Table 1-1 of SLAZ778A marks these for revision 0 only.
REV0_ONLY = {"LFOSC_ERR_01", "XTAL_ERR_01"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def recs(real):
    return [r for r in real.records if r.source.document_id == "SLAZ778"]


def test_slaz778_is_complete(recs):
    assert len(recs) == 24
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("A", "2026-11-13")
    }
    for r in recs:
        assert r.source.section == r.vendor_ref
        assert not r.unverified_fields, r.id
        if r.vendor_ref in REV0_ONLY:
            assert list(r.affected_silicon_revisions) == ["0"], r.id
            assert r.fixed_in_revision == "A", r.id
        else:
            assert list(r.affected_silicon_revisions) == ["0", "A"], r.id
            assert r.fixed_in_revision is None, r.id


def test_am13e230x_chip_and_majorrev(real):
    chip = real.find_chip("AM13E23019")
    assert real.find_chip("AM13E23017").key == chip.key
    assert [r.name for r in chip.revisions] == ["0", "A"]
    assert real.resolve_revision(chip, "1").name == "A"
    assert real.resolve_revision(chip, "0").name == "0"


def test_am13e230x_queries(real):
    tools = make_query_tools(real)
    clock_a = tools["check_before_coding"](
        chip="AM13E23019", peripheral="clock", silicon_revision="A"
    )
    assert {e["id"] for e in clock_a["errata"]} == {"ti-am13e230x-clock-syspll-err-01"}
    clock_0 = tools["check_before_coding"](
        chip="AM13E23019", peripheral="clock", silicon_revision="0"
    )
    assert {e["id"] for e in clock_0["errata"]} == {
        "ti-am13e230x-clock-syspll-err-01",
        "ti-am13e230x-clock-lfosc-err-01",
        "ti-am13e230x-clock-xtal-err-01",
    }
    lin = tools["check_before_coding"](
        chip="AM13E23018", peripheral="lin", silicon_revision="A"
    )
    assert {
        "ti-am13e230x-usart-unicommuart-err-02",
        "ti-am13e230x-usart-unicommuart-err-03",
    } <= {e["id"] for e in lin["errata"]}
