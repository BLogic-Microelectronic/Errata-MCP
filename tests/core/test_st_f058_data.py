"""Checks on the ES0263 data (data/st/stm32f0): STM32F058C8, STM32F058R8."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DATA_FILE = DATA_DIR / "st" / "stm32f0" / "errata-es0263.yaml"

pytestmark = pytest.mark.skipif(not DATA_FILE.is_file(), reason="ES0263 data absent")

PREFIX = "st-stm32f0-058-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0263_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0263"]
    sections = {r.source.section for r in recs}
    assert len(recs) == 54  # rows of ES0263 Rev 4, Table 2
    assert len(sections) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata are not limitations and have no record.
    assert not {'2.4.2', '2.8.1', '2.9.2', '2.12.6', '2.14.7'} & sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("4", "2020-10-15")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ['STM32F058x8'] for r in recs)
    # The summary table has one column, so every record names all its revisions.
    assert all(list(r.affected_silicon_revisions) == ['B', '1', '2'] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    # Section 2.2.1 is described in section 2 but is in neither summary table,
    # so it has no record.
    assert "2.2.1" not in sections
    assert not any(r.unverified_fields for r in recs)


def test_rev_ids(real):
    chip = real.find_chip("STM32F058C8")
    assert [(r.name, r.id_value) for r in chip.revisions] == [('B', '0x2000'), ('1', '0x2000'), ('2', '0x2000')]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    out = get_errata(chip="STM32F058R8T6", silicon_revision="0x2000", peripheral="gpio")
    assert PREFIX + "pc0-pc5-analog-leak-small-packages" in {e["id"] for e in out["errata"]}
