"""Checks on the STM32C551/C552/C562 data from ST ES0661 Rev 1 (data/st/stm32c5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0661_FILE = DATA_DIR / "st" / "stm32c5" / "errata-es0661.yaml"

pytestmark = pytest.mark.skipif(not ES0661_FILE.is_file(), reason="ES0661 data absent")

PARTS = ["STM32C551xC", "STM32C551xE", "STM32C552xC", "STM32C552xE", "STM32C562xE"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0602_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0661"]
    assert len(recs) == 23
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("1", "2026-02-05")
    }
    for r in recs:
        assert r.id.startswith("st-stm32c5-551-562-")
        assert r.family == "stm32c5"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Y"]
        assert r.fixed_in_revision is None


def test_chip_and_revision(real):
    for part in ("STM32C551VC", "STM32C562RE", "STM32C552KE"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [r.name for r in chip.revisions] == ["Y"]


def test_adc_items_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32C562RE", peripheral="adc")
    ids = {e["id"] for e in res["errata"]}
    assert ids == {
        "st-stm32c5-551-562-dual-injected-trigger-latency",
        "st-stm32c5-551-562-jadstp-shifts-regular-timing",
        "st-stm32c5-551-562-smptrig-blocks-injected",
    }
