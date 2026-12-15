"""Checks on the STM32F303x6/x8 data from ST ES0246 Rev 8 (data/st/stm32f3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0246_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0258.yaml"

pytestmark = pytest.mark.skipif(not ES0246_FILE.is_file(), reason="ES0246 data absent")

PARTS = ["STM32F303x6", "STM32F303x8"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0258_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0246"]
    assert len(recs) == 30
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("8", "2021-08-26")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f3-303x68-")
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None


def test_chip_and_revision(real):
    chip = real.find_chip("STM32F303K8")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ["Z"]


def test_vrefint_scaler_item_listed_for_comparator(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F303C6", peripheral="comparator")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32f3-303x68-vrefint-scaler-slow-first-start" in ids


def test_f303xbc_not_matched(real):
    assert list(real.find_chip("STM32F303CC").part_numbers) != PARTS
