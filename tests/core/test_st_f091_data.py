"""Checks on the ES0282 data (data/st/stm32f0): STM32F091xB, STM32F091xC."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DATA_FILE = DATA_DIR / "st" / "stm32f0" / "errata-es0282.yaml"

pytestmark = pytest.mark.skipif(not DATA_FILE.is_file(), reason="ES0282 data absent")

PREFIX = "st-stm32f0-091-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0282_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0282"]
    sections = {r.source.section for r in recs}
    assert len(recs) == 44  # rows of ES0282 Rev 4, Table 3
    assert len(sections) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata are not limitations and have no record.
    assert not {'2.13.4', '2.11.2', '2.8.2', '2.4.2', '2.7.1'} & sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2020-12-02")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ['STM32F091xB', 'STM32F091xC'] for r in recs)
    # Table 3 has one column, so every record names all its revisions.
    assert all(list(r.affected_silicon_revisions) == ['A'] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)


def test_rev_ids(real):
    chip = real.find_chip("STM32F091RC")
    assert [(r.name, r.id_value) for r in chip.revisions] == [('A', '0x1000')]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    out = get_errata(chip="STM32F091RCT6", silicon_revision="0x1000", peripheral="gpio")
    assert PREFIX + "lckr-otyper-high-pins" in {e["id"] for e in out["errata"]}
