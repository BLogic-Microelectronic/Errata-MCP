"""Checks on the STM32C5A3/C593/C591 data from ST ES0677 Rev 2 (data/st/stm32c5)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0677_FILE = DATA_DIR / "st" / "stm32c5" / "errata-es0677.yaml"

pytestmark = pytest.mark.skipif(not ES0677_FILE.is_file(), reason="ES0677 data absent")

PARTS = ["STM32C5A3xG", "STM32C593xE", "STM32C593xG", "STM32C591xE", "STM32C591xG"]
SECTIONS = (
    ["2.1.1", "2.2.1", "2.2.2", "2.2.3", "2.2.4", "2.2.5", "2.2.6"]
    + ["2.3.1", "2.3.2", "2.3.3", "2.4.1", "2.4.2", "2.4.3", "2.5.1"]
    + ["2.7.1", "2.7.2", "2.7.3", "2.8.1", "2.8.2", "2.9.1", "2.9.2"]
    + ["2.10.1", "2.10.2", "2.11.1", "2.12.1", "2.13.1", "2.13.2", "2.14.1"]
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0677_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0677"]
    assert sorted(r.source.section for r in recs) == sorted(SECTIONS)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("2", "2026-12-08")
    }
    for r in recs:
        assert r.id.startswith("st-stm32c5-5a3-")
        assert r.family == "stm32c5"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_eth_items_have_no_workaround(real):
    for slug in ("eth-slave-unreliable-144mhz", "eth-master-unreliable-144mhz"):
        rec = next(r for r in real.records if r.id == "st-stm32c5-5a3-" + slug)
        assert rec.peripheral == "ethernet"
        assert rec.workaround.status == "none"


def test_chip_and_revision(real):
    chip = real.find_chip("STM32C593xG")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ["Z"]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32C591xE", silicon_revision="Z")["errata"]
    assert "st-stm32c5-5a3-xspi-last-address-read-mismatch" in {e["id"] for e in out}
