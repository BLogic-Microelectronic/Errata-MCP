"""Checks on the STM32C051x6/x8 data from ST ES0624 Rev 1 (data/st/stm32c0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0624_FILE = DATA_DIR / "st" / "stm32c0" / "errata-es0624.yaml"

pytestmark = pytest.mark.skipif(not ES0624_FILE.is_file(), reason="ES0624 data absent")

PARTS = ["STM32C051x6", "STM32C051x8"]
SECTIONS = (
    ["2.2.1", "2.3.1", "2.4.1", "2.4.2", "2.4.3", "2.4.4", "2.5.1"]
    + ["2.6.1", "2.6.2", "2.6.3", "2.6.4", "2.7.1", "2.7.2"]
    + ["2.8.1", "2.8.2", "2.8.3", "2.8.4", "2.8.5"]
    + ["2.9.1", "2.9.2", "2.9.3", "2.9.4", "2.10.1", "2.10.2"]
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0624_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0624"]
    assert sorted(r.source.section for r in recs) == sorted(SECTIONS)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("1", "2024-12-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32c0-051-")
        assert r.family == "stm32c0"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_noisy_rx_has_a_workaround(real):
    # ES0624 Table 3 marks 2.9.2 "A", unlike ES0569 where the same title is "N".
    rec = next(r for r in real.records if r.id == "st-stm32c0-051-glitch-in-stop-bit")
    assert rec.workaround.status == "available"


def test_chip_and_revision(real):
    chip = real.find_chip("STM32C051x8")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32C051x6", silicon_revision="A")["errata"]
    assert "st-stm32c0-051-lse-disturbed-by-pc13-lqfp" in {e["id"] for e in out}
