"""Checks on the STM32U073/U083 data from ST ES0602 Rev 3 (data/st/stm32u0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0602_FILE = DATA_DIR / "st" / "stm32u0" / "errata-es0602.yaml"

pytestmark = pytest.mark.skipif(not ES0602_FILE.is_file(), reason="ES0602 data absent")

PARTS = ["STM32U073x8", "STM32U073xB", "STM32U073xC", "STM32U083xC"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0602_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0602"]
    assert len(recs) == 26
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("3", "2024-02-13")
    }
    for r in recs:
        assert r.id.startswith("st-stm32u0-073-083-")
        assert r.family == "stm32u0"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A"]
        assert r.fixed_in_revision is None


def test_chip_and_revision(real):
    for part in ("STM32U073RCT6", "STM32U083CC", "STM32U073K8"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [r.name for r in chip.revisions] == ["A"]


def test_lptim_items_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32U083RC", peripheral="timer")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32u0-073-083-lptim-arrm-cmpm-missed-slow-apb" in ids
    assert "st-stm32u0-073-083-lptim-irq-stuck-on-disable" in ids
    assert len(ids) == 6
