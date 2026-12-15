"""Checks on the STM32G553/G554/G563/G564 data from ST ES0656 Rev 1 (data/st/stm32g5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0656_FILE = DATA_DIR / "st" / "stm32g5" / "errata-es0656.yaml"

pytestmark = pytest.mark.skipif(not ES0656_FILE.is_file(), reason="ES0656 data absent")

PARTS = [
    "STM32G553xB",
    "STM32G553xC",
    "STM32G553xE",
    "STM32G554xC",
    "STM32G554xE",
    "STM32G563xE",
    "STM32G564xB",
    "STM32G564xC",
    "STM32G564xE",
]
FIXED_IN_Z = {"2.2.4", "2.2.7", "2.3.1", "2.3.3", "2.8.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0656_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0656"]
    assert len(recs) == 52
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("1", "2026-10-28")
    }
    for r in recs:
        assert r.id.startswith("st-stm32g5-553-564-")
        assert r.family == "stm32g5"
        assert list(r.part_numbers) == PARTS
        if r.source.section in FIXED_IN_Z:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "Z"]
            assert r.fixed_in_revision is None


def test_chips_and_revisions(real):
    for part in ("STM32G564RB", "STM32G554HE", "STM32G553VC"):
        chip = real.find_chip(part)
        assert "STM32G563xE" not in chip.part_numbers
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("A", "0x1000"),
            ("Z", "0x1001"),
        ]
    g563 = real.find_chip("STM32G563VE")
    assert list(g563.part_numbers) == ["STM32G563xE"]
    assert [(r.name, r.id_value) for r in g563.revisions] == [("A", None), ("Z", None)]


def test_fixed_item_not_on_rev_z(real):
    tools = make_core_tools(real)
    ids_a = {
        e["id"]
        for e in tools["get_errata"](chip="STM32G564RE", silicon_revision="A")["errata"]
    }
    ids_z = {
        e["id"]
        for e in tools["get_errata"](chip="STM32G564RE", silicon_revision="Z")["errata"]
    }
    pd = "st-stm32g5-553-564-pd8-pd9-pulls-follow-pc8-pc9"
    assert pd in ids_a and pd not in ids_z
    assert "st-stm32g5-553-564-xspi-dtr-divided-hclk" in ids_a & ids_z
