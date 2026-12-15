"""Checks on the STM32C031 data from ST ES0568 Rev 4 (data/st/stm32c0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0568_FILE = DATA_DIR / "st" / "stm32c0" / "errata-es0568.yaml"

pytestmark = pytest.mark.skipif(not ES0568_FILE.is_file(), reason="ES0568 data absent")

PARTS = ["STM32C031x4", "STM32C031x6"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0568_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0568"]
    assert len(recs) == 31  # rows of ES0568 Rev 4, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2023-06-22")
    }
    for r in recs:
        assert r.id.startswith("st-stm32c0-031-")
        assert list(r.part_numbers) == PARTS
        if r.source.section.startswith("2.2.") and r.source.section != "2.2.8":
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "Z"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32C031C6T6", "STM32C031F4P6", "STM32C031K6U6"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("Z", "0x1001")]


def test_rev_z_drops_system_items(real):
    tools = make_core_tools(real)
    a = {
        e["id"]
        for e in tools["get_errata"](chip="STM32C031C6", silicon_revision="A")["errata"]
    }
    z = {
        e["id"]
        for e in tools["get_errata"](chip="STM32C031C6", silicon_revision="Z")["errata"]
    }
    assert "st-stm32c0-031-pc14-hse-bypass-fails-48-pin" in a
    assert "st-stm32c0-031-pc14-hse-bypass-fails-48-pin" not in z
    assert "st-stm32c0-031-pc13-disturbs-lse" in z
    assert len(a) == 31
    assert len(z) == 24
    # The C011 records stay on their own parts.
    assert not any(i.startswith("st-stm32c0-011-") for i in a)
