"""Checks on the STM32F101/F102/F103x4/6 data from ST ES0348 Rev 10 (data/st/stm32f1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0348_FILE = DATA_DIR / "st" / "stm32f1" / "errata-es0348.yaml"

pytestmark = pytest.mark.skipif(not ES0348_FILE.is_file(), reason="ES0348 data absent")

PARTS = [
    "STM32F101x4",
    "STM32F101x6",
    "STM32F102x4",
    "STM32F102x6",
    "STM32F103x4",
    "STM32F103x6",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0348_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0348"]
    assert len(recs) == 54
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("10", "2022-06-20")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f1-103ld-")
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A", "1"]
        assert r.fixed_in_revision is None


def test_chip_and_revision(real):
    for part in ("STM32F103C6", "STM32F102R4", "STM32F101T6"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [r.name for r in chip.revisions] == ["A", "1"]


def test_usb_items_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F103C6", peripheral="usbd")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32f1-103ld-crc16-wrong-in-buffer" in ids
    assert len(ids) == 4


def test_medium_density_not_matched(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F103C8")
    assert not any(e["id"].startswith("st-stm32f1-103ld-") for e in res["errata"])
