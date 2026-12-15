"""Checks on the STM32F105/F107 data from ST ES022 Rev 11 (data/st/stm32f1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES022_FILE = DATA_DIR / "st" / "stm32f1" / "errata-es022.yaml"

pytestmark = pytest.mark.skipif(not ES022_FILE.is_file(), reason="ES022 data absent")

PARTS = ["STM32F105xx", "STM32F107xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es022_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES022"]
    assert len(recs) == 68
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("11", "2022-06-30")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f1-105-107-")
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z", "2"]
        assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32F105RC", "STM32F107VC"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [r.name for r in chip.revisions] == ["Z", "2"]


def test_ethernet_items_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F107VC", peripheral="ethernet")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32f1-105-107-eth-dma-stops-after-wfi" in ids
    assert len(ids) == 11
