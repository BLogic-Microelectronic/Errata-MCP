"""Checks on the MSPM0G322x/G122x (SLAZ796) and MSPM0G511x/G5187 (SLVSJM6A) data."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
sys.path.insert(0, str(ROOT / "importers" / "ti"))

import ti_table

G322X = DATA_DIR / "ti" / "mspm0g322x" / "errata-slaz796.yaml"
G511X = DATA_DIR / "ti" / "mspm0g511x" / "errata-slvsjm6.yaml"

pytestmark = pytest.mark.skipif(
    not (G322X.is_file() and G511X.is_file()), reason="MSPM0G data absent"
)

B_ONLY = {"BSL_ERR_02", "SYSPLL_ERR_01", "USB_ERR_03"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz796_document_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ796"]
    assert len(recs) == 38
    assert "FLASH_ERR_10" in {r.vendor_ref for r in recs}
    for r in recs:
        assert (r.source.document_revision, str(r.source.date)) == ("-", "2026-12")
        assert r.family == "mspm0g322x"
        assert r.source.section == r.vendor_ref
        assert list(r.affected_silicon_revisions) == ["A"], r.id
        assert r.fixed_in_revision is None
        assert not r.unverified_fields, r.id


def test_slvsjm6_document_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLVSJM6"]
    assert len(recs) == 67
    refs = {r.vendor_ref for r in recs}
    assert {f"UNICOMMUART_ERR_{n:02d}" for n in range(1, 16)} <= refs
    assert {f"USB_ERR_0{n}" for n in range(1, 5)} <= refs
    for r in recs:
        assert (r.source.document_revision, str(r.source.date)) == ("A", "2026-09")
        assert r.family == "mspm0g511x"
        assert not r.unverified_fields, r.id
        if r.vendor_ref in B_ONLY:
            assert list(r.affected_silicon_revisions) == ["B"], r.id
            assert r.fixed_in_revision == "C"
        else:
            assert list(r.affected_silicon_revisions) == ["B", "C"], r.id
            assert r.fixed_in_revision is None


def test_g322x_lookup(real):
    chip = real.find_chip("MSPM0G3228-Q1")
    assert list(chip.part_numbers) == ["MSPM0G322x", "MSPM0G122x"]
    assert real.find_chip("MSPM0G1227").key == chip.key
    assert real.find_chip("MSPM0G3218").key != chip.key
    assert real.resolve_revision(chip, "0").name == "A"
    tools = make_query_tools(real)
    flash = tools["check_before_coding"](
        chip="MSPM0G3228", peripheral="flash", silicon_revision="A"
    )
    ids = {e["id"] for e in flash["errata"]}
    assert "ti-mspm0g322x-flash-flash-err-10" in ids


def test_g511x_lookup(real):
    chip = real.find_chip("MSPM0G5187")
    assert real.find_chip("MSPM0G5117").key == chip.key
    assert [r.name for r in chip.revisions] == ["B", "C"]
    # Both revisions read DEVICEID.VERSION 0.
    assert real.resolve_revision(chip, "0") is None
    tools = make_query_tools(real)
    c = tools["check_before_coding"](
        chip="MSPM0G5187", peripheral="usb", silicon_revision="C"
    )
    b = tools["check_before_coding"](
        chip="MSPM0G5187", peripheral="usb", silicon_revision="B"
    )
    assert b["count"] == c["count"] + 1
    assert all(e["id"].startswith("ti-mspm0g511x-usbotg-") for e in b["errata"])


SLVSJM6_LIKE_TABLE = """\
1 Functional Advisories
✓ The check mark indicates that the issue is present in the specified revision.
                                          Rev B
                                      (Prototype X-
               Errata Number        Marked Products)        Rev C
               AES_ERR_01                  ✓                  ✓
               BSL_ERR_02                  ✓
6 Advisory Descriptions
"""


def test_heading_lines_above_the_rev_line_are_read_in_order():
    table = ti_table.matrix(SLVSJM6_LIKE_TABLE)
    assert table.problems == []
    assert table.rows == {"AES_ERR_01": ["B", "C"], "BSL_ERR_02": ["B"]}
