"""Checks on the STM32U3B5/U3C5 data from ST ES0659 Rev 2 (data/st/stm32u3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0659_FILE = DATA_DIR / "st" / "stm32u3" / "errata-es0659.yaml"

pytestmark = pytest.mark.skipif(not ES0659_FILE.is_file(), reason="ES0659 data absent")

PARTS = ["STM32U3B5xG", "STM32U3B5xI", "STM32U3C5xI"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0659_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0659"]
    assert len(recs) == 61
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # 2.2.9 is a documentation erratum and has no record.
    assert "2.2.9" not in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("2", "2026-09-28")
    }
    for r in recs:
        assert r.id.startswith("st-stm32u3-3b5-3c5-")
        assert r.family == "stm32u3"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_chip_and_revision(real):
    for part in ("STM32U3B5ZI", "STM32U3B5QG", "STM32U3C5VI"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]


def test_hsp_items_listed(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32U3C5RI", peripheral="dsp")
    assert {e["id"] for e in res["errata"]} == {
        "st-stm32u3-3b5-3c5-hsp-cnn-false-scheduler-error",
        "st-stm32u3-3b5-3c5-hsp-spurious-access-error",
    }
