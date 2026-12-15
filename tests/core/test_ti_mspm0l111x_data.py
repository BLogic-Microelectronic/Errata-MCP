"""Checks on the MSPM0L111x data from TI SLAZ759 (data/ti/mspm0l111x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ759_FILE = DATA_DIR / "ti" / "mspm0l111x" / "errata-slaz759.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ759_FILE.is_file(), reason="SLAZ759 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz759_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ759"]
    assert len(recs) == 59  # functional advisory table of SLAZ759B
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 59
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("B", "2026-07-31")
    }
    assert all(list(r.affected_silicon_revisions) == ["A", "B"] for r in recs)
    assert list(refs["FLASH_ERR_09"].part_numbers) == ["MSPM0L1116"]
    assert {"GPIO_ERR_05", "PMCU_ERR_14", "SYSCTL_ERR_10"} <= set(refs)


def test_mspm0l111x_chip_and_revisions(real):
    chip = real.find_chip("MSPM0L1117")
    assert list(chip.part_numbers) == ["MSPM0L111x"]
    # MSPM0L1106 stays with the SLAZ741 group.
    assert real.find_chip("MSPM0L1106").key != chip.key
    assert [r.name for r in chip.revisions] == ["A", "B"]
    assert real.resolve_revision(chip, "0x0") is None  # A and B share 0x0


def test_flash_err_09_only_on_mspm0l1116(real):
    tools = make_query_tools(real)
    ids = {
        p: {
            e["vendor_ref"]
            for e in tools["check_before_coding"](chip=p, peripheral="flash")["errata"]
        }
        for p in ("MSPM0L1116", "MSPM0L1117")
    }
    assert "FLASH_ERR_09" in ids["MSPM0L1116"]
    assert "FLASH_ERR_09" not in ids["MSPM0L1117"]
