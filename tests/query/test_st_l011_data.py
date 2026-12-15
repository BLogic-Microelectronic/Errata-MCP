"""Checks on the STM32L011/L021 data from ST ES0332 Rev 6 (data/st/stm32l0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0332_FILE = DATA_DIR / "st" / "stm32l0" / "errata-es0332.yaml"

pytestmark = pytest.mark.skipif(not ES0332_FILE.is_file(), reason="ES0332 data absent")

PARTS = ["STM32L011xx", "STM32L021xx"]
ALL = ["A", "1", "Z"]
L011_ONLY = {"2.1.2", "2.1.3", "2.8.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0332_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0332"]
    assert len(recs) == 46
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2024-08-01")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l0-011-")
        assert r.fixed_in_revision is None
        if r.source.section in L011_ONLY:
            assert list(r.part_numbers) == ["STM32L011xx"]
            assert list(r.affected_silicon_revisions) == ["A"]
        else:
            assert list(r.part_numbers) == PARTS
            assert list(r.affected_silicon_revisions) == ALL


def test_rev_ids(real):
    l011 = real.find_chip("STM32L011K4")
    assert list(l011.part_numbers) == ["STM32L011xx"]
    assert [r.name for r in l011.revisions] == ["A"]
    assert resolve_revision(real, l011, "0x1000").name == "A"
    l021 = real.find_chip("STM32L021K4")
    assert list(l021.part_numbers) == ["STM32L021xx"]
    assert [r.name for r in l021.revisions] == ["1", "Z"]


def test_l011_only_items_not_listed_for_l021(real):
    tools = make_core_tools(real)
    l021 = {e["id"] for e in tools["get_errata"](chip="STM32L021K4")["errata"]}
    l011 = {e["id"] for e in tools["get_errata"](chip="STM32L011K4")["errata"]}
    assert "st-stm32l0-011-iwdg-no-reset" in l011
    assert "st-stm32l0-011-iwdg-no-reset" not in l021


def test_usart2_dma_item_listed_for_usart(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32L021K4", peripheral="usart")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32l0-011-usart2-rx-dma-ch3" in ids
    assert "st-stm32l0-011-lpuart1-rx-dma-ch5" in ids
