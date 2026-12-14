"""Checks on the STM32L011/L021 data from ST ES0332 Rev 5 (data/st/stm32l0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from errata_guard.core import load_dataset, resolve_revision
from errata_guard.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0332_FILE = DATA_DIR / "st" / "stm32l0" / "errata-es0332.yaml"

pytestmark = pytest.mark.skipif(not ES0332_FILE.is_file(), reason="ES0332 data absent")

PARTS = ["STM32L011xx", "STM32L021xx"]
ALL = ["A", "1", "Z"]
FIXED_IN_1 = {"2.1.2", "2.1.3", "2.8.1"}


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
        assert list(r.part_numbers) == PARTS
        if r.source.section in FIXED_IN_1:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "1"
        else:
            assert list(r.affected_silicon_revisions) == ALL
            assert r.fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32L011K4")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ALL
    assert resolve_revision(real, chip, "0x1000").name == "A"


def test_usart2_dma_item_listed_for_usart(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32L021K4", peripheral="usart")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32l0-011-usart2-rx-dma-ch3" in ids
    assert "st-stm32l0-011-lpuart1-rx-dma-ch5" in ids
