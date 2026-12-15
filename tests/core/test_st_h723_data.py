"""Checks on the STM32H723/H733/H725/H735/H730 data from ST ES0491 (data/st/stm32h7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0491_FILE = DATA_DIR / "st" / "stm32h7" / "errata-es0491.yaml"

pytestmark = pytest.mark.skipif(not ES0491_FILE.is_file(), reason="ES0491 data absent")

PARTS = ["STM32H723xx", "STM32H733xx", "STM32H725xx", "STM32H735xx", "STM32H730xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0491_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0491"]
    assert len(recs) == 98  # rows of ES0491 Rev 9, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("9", "2024-06-17")
    }
    assert all(list(r.part_numbers) == PARTS for r in recs)
    by_section = {r.source.section: r for r in recs}
    # Fixed in revision Z (Table 3 marks revision A only).
    for s in ("2.10.7", "2.10.8", "2.10.9", "2.13.1"):
        assert list(by_section[s].affected_silicon_revisions) == ["A"]
        assert by_section[s].fixed_in_revision == "Z"
    # Present on revision Z only.
    assert list(by_section["2.2.2"].affected_silicon_revisions) == ["Z"]
    others = [r for s, r in by_section.items() if s not in ("2.10.7", "2.10.8", "2.10.9", "2.13.1", "2.2.2")]
    assert all(list(r.affected_silicon_revisions) == ["A", "Z"] for r in others)
    assert all(r.fixed_in_revision is None for r in others)


@pytest.mark.parametrize("chip_name", ["STM32H723ZG", "STM32H735IG", "STM32H730VB"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("Z", "0x1001")]
    assert real.resolve_revision(chip, "0x1001").name == "Z"
    assert resolve_revision(real, chip, "A").name == "A"


def test_adc_answer_for_h723(real):
    check = make_query_tools(real)["check_before_coding"]
    rev_a = {e["id"] for e in check(chip="STM32H723ZG", peripheral="adc", silicon_revision="A")["errata"]}
    rev_z = {e["id"] for e in check(chip="STM32H723ZG", peripheral="adc", silicon_revision="Z")["errata"]}
    assert "st-stm32h7-723-adc3-data-corrupted-on-channel-switch" in rev_a
    assert "st-stm32h7-723-adc3-data-corrupted-on-channel-switch" not in rev_z
    assert "st-stm32h7-723-adc-concurrent-instances-accuracy" in rev_z
    # The STM32H743 records stay on their own parts.
    assert not any(i.startswith("st-stm32h7-743-") for i in rev_a | rev_z)
