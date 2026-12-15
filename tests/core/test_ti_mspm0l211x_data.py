"""Checks on the MSPM0L112x/MSPM0L211x data from TI SLAZ766 (data/ti/mspm0l211x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SLAZ766_FILE = DATA_DIR / "ti" / "mspm0l211x" / "errata-slaz766.yaml"

pytestmark = pytest.mark.skipif(
    not SLAZ766_FILE.is_file(), reason="SLAZ766 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz766_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ766"]
    assert len(recs) == 43  # functional advisory table of SLAZ766A
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 43
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("A", "2026-08-18")
    }
    assert all(list(r.affected_silicon_revisions) == ["A"] for r in recs)
    # Described in the sheet but absent from its advisory table.
    assert not {"UNICOMMUART_ERR_08", "UNICOMMUART_ERR_11"} & set(refs)
    assert {"COMP_ERR_06", "SYSCTL_ERR_11", "UNICOMMSPI_ERR_04"} <= set(refs)


def test_mspm0l211x_chip_and_revisions(real):
    chip = real.find_chip("MSPM0L2116")
    assert list(chip.part_numbers) == ["MSPM0L112x", "MSPM0L211x"]
    assert real.find_chip("MSPM0L1126").key == chip.key
    # Neighbouring MSPM0L groups keep their own sheets.
    assert real.find_chip("MSPM0L1117").key != chip.key
    assert real.find_chip("MSPM0L2228").key != chip.key
    assert [r.name for r in chip.revisions] == ["A"]
    assert real.resolve_revision(chip, "0").name == "A"


def test_unicomm_uart_query(real):
    tools = make_query_tools(real)
    got = {
        e["vendor_ref"]
        for e in tools["check_before_coding"](
            chip="MSPM0L2116", peripheral="uart", silicon_revision="A"
        )["errata"]
    }
    assert {"UNICOMMUART_ERR_06", "UNICOMMUART_ERR_10"} <= got
