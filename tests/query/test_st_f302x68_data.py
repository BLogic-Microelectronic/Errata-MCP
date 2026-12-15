"""Checks on the STM32F302x6/x8 data from ST ES0247 Rev 8 (data/st/stm32f3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0247_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0247.yaml"

pytestmark = pytest.mark.skipif(not ES0247_FILE.is_file(), reason="ES0247 data absent")

PARTS = ["STM32F302x6", "STM32F302x8"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0247_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0247"]
    assert len(recs) == 39
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("8", "2019-02-28")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f3-302x68-")
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None


def test_rev_id_and_chip_match(real):
    chip = real.find_chip("STM32F302K8")
    assert list(chip.part_numbers) == PARTS
    assert resolve_revision(real, chip, "0x1001").name == "Z"
    other = real.find_chip("STM32F302CC")
    assert list(other.part_numbers) == ["STM32F302xB", "STM32F302xC"]


def test_usart1_clock_item_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F302R6", peripheral="usart")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32f3-302x68-usart1-pclk-uses-pclk1" in ids
