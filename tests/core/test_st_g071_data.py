"""Checks on the STM32G071xx data from ST ES0418 (data/st/stm32g0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0418_FILE = DATA_DIR / "st" / "stm32g0" / "errata-es0418.yaml"

pytestmark = pytest.mark.skipif(not ES0418_FILE.is_file(), reason="ES0418 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0418_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0418"]
    assert len(recs) == 54  # rows of ES0418 Rev 6, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.10", "2.6.6", "2.11.4", "2.12.3"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2026-09-29")
    }
    by_section = {r.source.section: r for r in recs}
    assert list(by_section["2.2.3"].affected_silicon_revisions) == ["B"]
    assert by_section["2.2.3"].fixed_in_revision == "Y"
    assert list(by_section["2.2.12"].affected_silicon_revisions) == ["B", "Y", "1", "2"]
    assert by_section["2.2.12"].fixed_in_revision == "X"
    assert list(by_section["2.2.1"].affected_silicon_revisions) == ["B", "Y", "1", "2", "X", "3"]


def test_rev_ids_shared_by_markings(real):
    chip = real.find_chip("STM32G071RB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("B", "0x2000"),
        ("Y", "0x2001"),
        ("1", "0x2001"),
        ("2", "0x2001"),
        ("X", "0x2003"),
        ("3", "0x2003"),
    ]


def test_shared_rev_id_answers_for_all_its_markings(real):
    get_errata = make_core_tools(real)["get_errata"]
    shared = get_errata(chip="STM32G071RBT6", silicon_revision="0x2001", peripheral="adc")
    one = get_errata(chip="STM32G071RBT6", silicon_revision="1", peripheral="adc")
    assert {e["id"] for e in shared["errata"]} == {e["id"] for e in one["errata"]}
    assert any("ES0418 Table 2" in n for n in shared["notes"])
    rev_b = get_errata(chip="STM32G071RBT6", silicon_revision="0x2000", peripheral="adc")
    assert "st-stm32g0-071-offset-out-of-spec-low-vref" in {e["id"] for e in rev_b["errata"]}
    assert "st-stm32g0-071-offset-out-of-spec-low-vref" not in {e["id"] for e in one["errata"]}
