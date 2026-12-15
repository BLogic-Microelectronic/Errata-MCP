"""Checks on the STM32C011 data from ST ES0569 Rev 4 (data/st/stm32c0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0569_FILE = DATA_DIR / "st" / "stm32c0" / "errata-es0569.yaml"

pytestmark = pytest.mark.skipif(not ES0569_FILE.is_file(), reason="ES0569 data absent")

PARTS = ["STM32C011x4", "STM32C011x6"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0569_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0569"]
    assert len(recs) == 28
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2023-06-22")
    }
    for r in recs:
        assert r.id.startswith("st-stm32c0-011-")
        assert list(r.part_numbers) == PARTS
        if r.source.section.startswith("2.2."):
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "Z"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32C011F4P6", "STM32C011J6M6"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [r.name for r in chip.revisions] == ["A", "Z"]


def test_rev_z_drops_system_items(real):
    tools = make_core_tools(real)
    a = {
        e["id"]
        for e in tools["get_errata"](chip="STM32C011F6", silicon_revision="A")["errata"]
    }
    z = {
        e["id"]
        for e in tools["get_errata"](chip="STM32C011F6", silicon_revision="Z")["errata"]
    }
    assert "st-stm32c0-011-hsidiv-stop-deadlock" in a
    assert "st-stm32c0-011-hsidiv-stop-deadlock" not in z
    assert len(a) == 28
    assert len(z) == 23
