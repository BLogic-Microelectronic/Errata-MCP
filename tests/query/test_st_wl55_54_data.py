"""Checks on the STM32WL55/WL54 data from ST ES0500 Rev 6 (data/st/stm32wl)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0500_FILE = DATA_DIR / "st" / "stm32wl" / "errata-es0500.yaml"

pytestmark = pytest.mark.skipif(not ES0500_FILE.is_file(), reason="ES0500 data absent")

PARTS = ["STM32WL55xC", "STM32WL54xC"]
Z_ONLY = {
    "2.2.1",
    "2.2.2",
    "2.2.4",
    "2.2.5",
    "2.2.8",
    "2.2.11",
    "2.2.12",
    "2.2.13",
    "2.2.14",
    "2.2.15",
    "2.2.16",
    "2.2.17",
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0500_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0500"]
    assert len(recs) == 50
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Table 4 documentation erratum has no record.
    assert "2.4.1" not in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2025-01-24")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wl-55-")
        assert r.family == "stm32wl"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields
        if r.source.section in Z_ONLY:
            assert list(r.affected_silicon_revisions) == ["Z"]
            assert r.fixed_in_revision == "Y"
        else:
            assert list(r.affected_silicon_revisions) == ["Z", "Y"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32WL55JC", "STM32WL55CC", "STM32WL54UC"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("Z", "0x1001"),
            ("Y", "0x1003"),
        ]


def test_revision_filter(real):
    tools = make_core_tools(real)

    def ids(rev):
        out = tools["get_errata"](chip="STM32WL55JC", silicon_revision=rev)["errata"]
        return {e["id"] for e in out}

    z, y = ids("Z"), ids("Y")
    assert "st-stm32wl-55-flash-pcrop-not-working" in z - y
    assert "st-stm32wl-55-lora-500khz-sensitivity-loss" in z & y
