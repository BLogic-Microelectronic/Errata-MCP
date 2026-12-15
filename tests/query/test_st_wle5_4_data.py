"""Checks on the STM32WLE5/WLE4 data from ST ES0506 Rev 5 (data/st/stm32wl)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0506_FILE = DATA_DIR / "st" / "stm32wl" / "errata-es0506.yaml"

pytestmark = pytest.mark.skipif(not ES0506_FILE.is_file(), reason="ES0506 data absent")

PARTS = [
    "STM32WLE5x8",
    "STM32WLE5xB",
    "STM32WLE5xC",
    "STM32WLE4x8",
    "STM32WLE4xB",
    "STM32WLE4xC",
]
Z_ONLY = {"2.2.1", "2.2.3", "2.2.4", "2.2.7", "2.2.10", "2.2.11", "2.2.12", "2.2.13"}
# Printed in the body but missing from Table 3.
NO_ROW = {"2.8.2"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0506_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0506"]
    assert len(recs) == 45
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("5", "2023-03-17")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wl-e5-")
        assert r.family == "stm32wl"
        assert list(r.part_numbers) == PARTS
        if r.source.section in NO_ROW:
            assert list(r.unverified_fields) == ["affected_silicon_revisions"]
        else:
            assert not r.unverified_fields
        if r.source.section in Z_ONLY:
            assert list(r.affected_silicon_revisions) == ["Z"]
            assert r.fixed_in_revision == "Y"
        else:
            assert list(r.affected_silicon_revisions) == ["Z", "Y"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32WLE5JC", "STM32WLE5CB", "STM32WLE4U8"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("Z", "0x1001"),
            ("Y", "0x1003"),
        ]


def test_revision_filter(real):
    tools = make_core_tools(real)

    def ids(rev):
        out = tools["get_errata"](chip="STM32WLE5JC", silicon_revision=rev)["errata"]
        return {e["id"] for e in out}

    z, y = ids("Z"), ids("Y")
    assert "st-stm32wl-e5-flash-pcrop-not-working" in z - y
    assert "st-stm32wl-e5-lora-500khz-sensitivity-loss" in z & y
