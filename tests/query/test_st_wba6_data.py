"""Checks on the STM32WBA62/63/64/65 data from ST ES0644 Rev 4 (data/st/stm32wba)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0644_FILE = DATA_DIR / "st" / "stm32wba" / "errata-es0644.yaml"

pytestmark = pytest.mark.skipif(not ES0644_FILE.is_file(), reason="ES0644 data absent")

PARTS = [
    "STM32WBA62xG",
    "STM32WBA62xI",
    "STM32WBA63xG",
    "STM32WBA63xI",
    "STM32WBA64xG",
    "STM32WBA64xI",
    "STM32WBA65xG",
    "STM32WBA65xI",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0644_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0644"]
    assert len(recs) == 37
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2026-06-23")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wba-62-65-")
        assert r.family == "stm32wba"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None
    unverified = {
        r.source.section: list(r.unverified_fields) for r in recs if r.unverified_fields
    }
    assert unverified == {"2.2.9": ["workaround"]}


def test_chip_and_revision(real):
    for part in ("STM32WBA65RI", "STM32WBA62PG", "STM32WBA63CI"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001")]


def test_radio_items_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32WBA65RI", peripheral="radio")
    assert {e["id"] for e in res["errata"]} == {
        "st-stm32wba-62-65-ble-channels-15-31-deviation",
        "st-stm32wba-62-65-ble-rssi-nonlinear",
    }
