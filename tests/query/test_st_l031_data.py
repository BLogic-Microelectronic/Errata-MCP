"""Checks on the STM32L031/L041 data from ST ES0322 Rev 5 (data/st/stm32l0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0322_FILE = DATA_DIR / "st" / "stm32l0" / "errata-es0322.yaml"

pytestmark = pytest.mark.skipif(not ES0322_FILE.is_file(), reason="ES0322 data absent")

PARTS = ["STM32L031xx", "STM32L041xx"]
ALL = ["A", "B", "Y", "1", "X"]
FIXED_IN_B = {"2.1.2", "2.1.3", "2.1.7", "2.1.9", "2.2.1", "2.2.2", "2.5.2", "2.13.7"}
FIXED_IN_Y = {"2.1.4", "2.1.6"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0322_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0322"]
    assert len(recs) == 60
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("5", "2024-08-01")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l0-031-")
        assert list(r.part_numbers) == PARTS
        sec = r.source.section
        if sec in FIXED_IN_B:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "B"
        elif sec in FIXED_IN_Y:
            assert list(r.affected_silicon_revisions) == ["A", "B"]
            assert r.fixed_in_revision == "Y"
        else:
            assert list(r.affected_silicon_revisions) == ALL
            assert r.fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32L031K6")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ALL
    assert resolve_revision(real, chip, "0x1000").name == "A"
    assert resolve_revision(real, chip, "0x2008").name == "Y"


def test_sram_limit_only_rev_a(real):
    tools = make_core_tools(real)
    rid = "st-stm32l0-031-sram-limited-4kb"
    a = tools["get_errata"](chip="STM32L041K6", peripheral="ram", silicon_revision="A")
    b = tools["get_errata"](chip="STM32L041K6", peripheral="ram", silicon_revision="B")
    assert rid in {e["id"] for e in a["errata"]}
    assert rid not in {e["id"] for e in b["errata"]}
