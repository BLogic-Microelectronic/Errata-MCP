"""Checks on the STM32WBA52/54/55 data from ST ES0592 Rev 7 (data/st/stm32wba)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0592_FILE = DATA_DIR / "st" / "stm32wba" / "errata-es0592.yaml"

pytestmark = pytest.mark.skipif(not ES0592_FILE.is_file(), reason="ES0592 data absent")

PARTS = [
    "STM32WBA52xE",
    "STM32WBA52xG",
    "STM32WBA54xE",
    "STM32WBA54xG",
    "STM32WBA55xE",
    "STM32WBA55xG",
]
B_ONLY = {"2.2.18", "2.2.24"}
A_ONLY = {
    "2.1.2",
    "2.2.1",
    "2.2.2",
    "2.2.3",
    "2.2.4",
    "2.2.5",
    "2.2.6",
    "2.2.7",
    "2.2.8",
    "2.2.9",
    "2.2.12",
    "2.2.13",
    "2.2.14",
    "2.2.15",
    "2.2.16",
    "2.3.2",
    "2.4.1",
    "2.5.1",
    "2.9.4",
    "2.10.3",
    "2.11.3",
    "2.12.1",
    "2.14.2",
    "2.14.3",
    "2.14.4",
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0592_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0592"]
    assert len(recs) == 57
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Table 4 documentation errata have no record.
    assert not {"2.3.4", "2.6.1", "2.7.1"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2026-02-11")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wba-52-")
        assert r.family == "stm32wba"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields
        if r.source.section in A_ONLY:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "B"
        elif r.source.section in B_ONLY:
            assert list(r.affected_silicon_revisions) == ["B"]
            assert r.fixed_in_revision is None
        else:
            assert list(r.affected_silicon_revisions) == ["A", "B"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32WBA52CG", "STM32WBA54KE", "STM32WBA55UG"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("A", "0x1000"),
            ("B", "0x2000"),
        ]


def test_revision_filter(real):
    tools = make_core_tools(real)

    def ids(rev):
        out = tools["get_errata"](chip="STM32WBA55CG", silicon_revision=rev)["errata"]
        return {e["id"] for e in out}

    a, b = ids("A"), ids("B")
    assert "st-stm32wba-52-sfi-not-implemented" in a - b
    assert "st-stm32wba-52-audio-sync-regs-locked-when-cen" in b - a
    assert "st-stm32wba-52-ble-rssi-nonlinear" in a & b
