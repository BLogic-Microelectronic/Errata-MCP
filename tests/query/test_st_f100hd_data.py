"""Checks on the STM32F100xC/D/E data from ST ES0136 Rev 7 (data/st/stm32f1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0136_FILE = DATA_DIR / "st" / "stm32f1" / "errata-es0136.yaml"

pytestmark = pytest.mark.skipif(not ES0136_FILE.is_file(), reason="ES0136 data absent")

PARTS = ["STM32F100xC", "STM32F100xD", "STM32F100xE"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0136_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0136"]
    assert len(recs) == 53
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2022-08-19")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f1-100hd-")
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A"]
        assert r.fixed_in_revision is None


def test_chip_and_revision(real):
    for part in ("STM32F100RC", "STM32F100ZE"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [r.name for r in chip.revisions] == ["A"]


def test_i2c_pin_conflicts_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F100VE", peripheral="gpio")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32f1-100hd-i2c1-smba-conflicts-spi3-mosi" in ids
    assert "st-stm32f1-100hd-i2c2-smba-conflicts-spi2-usart3-pb12" in ids


def test_f101_not_matched(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F101RC")
    assert not any(e["id"].startswith("st-stm32f1-100hd-") for e in res["errata"])
