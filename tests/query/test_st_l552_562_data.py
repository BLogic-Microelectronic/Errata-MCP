"""Checks on the STM32L552/L562 data from ST ES0448 Rev 9 (data/st/stm32l5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0448_FILE = DATA_DIR / "st" / "stm32l5" / "errata-es0448.yaml"

pytestmark = pytest.mark.skipif(not ES0448_FILE.is_file(), reason="ES0448 data absent")

PARTS = ["STM32L552xC", "STM32L552xE", "STM32L562xE"]
A_ONLY = {
    "2.2.2",
    "2.2.3",
    "2.2.4",
    "2.2.6",
    "2.2.7",
    "2.2.8",
    "2.2.9",
    "2.2.10",
    "2.2.11",
    "2.2.12",
    "2.2.13",
    "2.2.14",
    "2.2.15",
    "2.5.7",
    "2.6.8",
    "2.12.3",
    "2.15.3",
    "2.18.4",
    "2.19.1",
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0448_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0448"]
    assert len(recs) == 98
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Table 4 documentation errata have no record.
    for doc in ("2.5.15", "2.13.4"):
        assert doc not in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("9", "2023-09-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l5-552-562-")
        assert r.family == "stm32l5"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields
        sec = r.source.section
        if sec in A_ONLY:
            expected = (["A"], "B")
        elif sec == "2.2.16":
            expected = (["A", "B"], "Z")
        elif sec == "2.2.17":
            expected = (["B"], "Z")
        else:
            expected = (["A", "B", "Z"], None)
        assert (list(r.affected_silicon_revisions), r.fixed_in_revision) == expected


def test_chip_and_revisions(real):
    for part in ("STM32L552ZE", "STM32L552CC", "STM32L562VE"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("A", "0x1000"),
            ("B", "0x2000"),
            ("Z", "0x2001"),
        ]


def test_revision_filter(real):
    tools = make_core_tools(real)

    def ids(rev):
        out = tools["get_errata"](chip="STM32L552ZE", silicon_revision=rev)["errata"]
        return {e["id"] for e in out}

    a, b, z = ids("A"), ids("B"), ids("Z")
    pfx = "st-stm32l5-552-562-"
    assert pfx + "stop2-overconsumption-pa15-pullup" in a - b
    assert pfx + "smps-regulation-lost-entering-lp" in (a & b) - z
    assert pfx + "smps-state-unpredictable-after-bypass-power-cycle" in b - a - z
    assert pfx + "sram-first-write-lost-after-reset" in a & b & z
