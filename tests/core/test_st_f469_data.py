"""Checks on the STM32F469xx/STM32F479xx data from ST ES0321 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0321_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0321.yaml"

pytestmark = pytest.mark.skipif(not ES0321_FILE.is_file(), reason="ES0321 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0321_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0321"]
    assert len(recs) == 90  # limitations in ES0321 Rev 14, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert "2.9.2" not in sections  # documentation erratum (Table 4)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("14", "2026-07-17")
    }
    assert all(list(r.affected_silicon_revisions) == ["A", "1"] for r in recs)
    assert all(list(r.part_numbers) == ["STM32F469xx", "STM32F479xx"] for r in recs)
    by_sec = {r.source.section: r for r in recs}
    # ES0321 names the memory controller FMC.
    assert all("FSMC" not in r.title for r in recs)
    assert by_sec["2.2.14"].peripheral == "fsmc"


def test_shared_rev_id(real):
    chip = real.find_chip("STM32F479NI")
    assert list(chip.part_numbers) == ["STM32F469xx", "STM32F479xx"]
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("1", "0x1000")]
    assert real.resolve_revision(chip, "0x1000") is None
    assert resolve_revision(real, chip, "A").name == "A"


def test_f469_fmc_answer(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32F469NI", peripheral="fmc", silicon_revision="1")["errata"]}
    assert "st-stm32f4-469-fmc-sdnwen-not-on-pa7" in ids
    assert all(i.startswith("st-stm32f4-469-") for i in ids)
