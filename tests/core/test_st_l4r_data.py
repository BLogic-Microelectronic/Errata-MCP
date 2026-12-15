"""Checks on the STM32L4R/L4S data from ST ES0393 (data/st/stm32l4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0393_FILE = DATA_DIR / "st" / "stm32l4" / "errata-es0393.yaml"

pytestmark = pytest.mark.skipif(not ES0393_FILE.is_file(), reason="ES0393 data absent")

PARTS = ["STM32L4Rxxx", "STM32L4Sxxx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0393_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0393"]
    assert len(recs) == 97  # rows of ES0393 Rev 10, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("10", "2022-03-11")
    }
    assert all(list(r.part_numbers) == PARTS for r in recs)
    by_section = {r.source.section: r for r in recs}
    # Fixed in W: 2.2.8, 2.2.9, 2.2.10, 2.2.13, 2.10.7; fixed in V: 2.7.3.
    for s in ("2.2.8", "2.2.9", "2.2.10", "2.2.13", "2.10.7"):
        assert list(by_section[s].affected_silicon_revisions) == ["Y"]
        assert by_section[s].fixed_in_revision == "W"
    assert list(by_section["2.7.3"].affected_silicon_revisions) == ["Y", "W"]
    assert by_section["2.7.3"].fixed_in_revision == "V"
    # 2.7.4 appears in revision V only.
    assert list(by_section["2.7.4"].affected_silicon_revisions) == ["V"]
    assert by_section["2.7.4"].fixed_in_revision is None
    others = [r for s, r in by_section.items() if s not in {"2.2.8", "2.2.9", "2.2.10", "2.2.13", "2.10.7", "2.7.3", "2.7.4"}]
    assert all(list(r.affected_silicon_revisions) == ["Y", "W", "V"] for r in others)


@pytest.mark.parametrize("chip_name", ["STM32L4R5ZI", "STM32L4R9AG", "STM32L4S7VI"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("Y", "0x1003"),
        ("W", "0x100F"),
        ("V", "0x101F"),
    ]
    assert real.resolve_revision(chip, "0x100F").name == "W"
    assert resolve_revision(real, chip, "V").name == "V"


def test_octospi_answer_for_l4r5(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32L4R5ZI", peripheral="qspi", silicon_revision="V")["errata"]}
    assert "st-stm32l4-4r5-octospi-csbound-not-usable" in ids
    assert "st-stm32l4-4r5-octospi-mm-write-timeout-deadlock" in ids
    # The STM32L476 records stay on their own parts.
    assert not any(i.startswith("st-stm32l4-476-") for i in ids)


def test_fixed_rows_drop_out_on_v(real):
    check = make_query_tools(real)["check_before_coding"]
    rid = "st-stm32l4-4r5-ltdc-dsi-broken-after-stop2"
    on_y = {e["id"] for e in check(chip="STM32L4R9ZI", peripheral="ltdc", silicon_revision="Y")["errata"]}
    on_v = {e["id"] for e in check(chip="STM32L4R9ZI", peripheral="ltdc", silicon_revision="V")["errata"]}
    assert rid in on_y
    assert rid not in on_v
