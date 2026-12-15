"""Checks on the STM32G534/G544 data from ST ES0657 Rev 1 (data/st/stm32g5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0657_FILE = DATA_DIR / "st" / "stm32g5" / "errata-es0657.yaml"

pytestmark = pytest.mark.skipif(not ES0657_FILE.is_file(), reason="ES0657 data absent")

PARTS = ["STM32G534xC", "STM32G544x8", "STM32G544xB", "STM32G544xC"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0657_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0657"]
    assert len(recs) == 37
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("1", "2026-10-28")
    }
    for r in recs:
        assert r.id.startswith("st-stm32g5-534-544-")
        assert r.family == "stm32g5"
        assert list(r.part_numbers) == PARTS
        if r.source.section == "2.2.4":
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "Z"]
            assert r.fixed_in_revision is None


def test_chips_and_revisions(real):
    for part in ("STM32G544KB", "STM32G544R8", "STM32G534MC"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("A", "0x1000"),
            ("Z", "0x1001"),
        ]


def test_flash_last_byte_addresses(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32G544KB", peripheral="flash")
    by_id = {e["id"]: e for e in res["errata"]}
    assert "st-stm32g5-534-544-flash-last-byte-hardfault" in by_id
    rec = next(
        r
        for r in real.records
        if r.id == "st-stm32g5-534-544-flash-last-byte-hardfault"
    )
    assert "0x0800 FFFF" in rec.description_summary
