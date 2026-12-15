"""Checks on the STM32U575xx/STM32U585xx data from ST ES0499 (data/st/stm32u5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0499_FILE = DATA_DIR / "st" / "stm32u5" / "errata-es0499.yaml"

pytestmark = pytest.mark.skipif(not ES0499_FILE.is_file(), reason="ES0499 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0499_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0499"]
    assert len(recs) == 99  # rows of ES0499 Rev 12, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata are not limitations and have no record.
    docs = {"2.2.23", "2.6.9", "2.6.15", "2.7.1", "2.8.3", "2.14.1", "2.15.1"}
    assert not docs & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("12", "2026-06-24")
    }
    by_section = {r.source.section: r for r in recs}
    # Cells with a footnote mark after a space ("N (3)", "A (2)").
    assert list(by_section["2.2.17"].affected_silicon_revisions) == ["X"]
    assert by_section["2.2.17"].fixed_in_revision == "W"
    assert by_section["2.2.18"].workaround.status.value == "available"
    # Only the middle revision is affected.
    assert list(by_section["2.2.22"].affected_silicon_revisions) == ["W"]
    assert by_section["2.2.22"].fixed_in_revision == "U"
    # Not affected on the first revision.
    assert list(by_section["2.5.4"].affected_silicon_revisions) == ["W", "U"]
    assert by_section["2.5.4"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32U585AI")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("X", "0x2001"),
        ("W", "0x3001"),
        ("U", "0x3007"),
    ]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    by_id = get_errata(chip="STM32U575ZIT6Q", silicon_revision="0x3001", peripheral="power")
    by_name = get_errata(chip="STM32U575ZIT6Q", silicon_revision="W", peripheral="power")
    assert {e["id"] for e in by_id["errata"]} == {e["id"] for e in by_name["errata"]}
    assert "st-stm32u5-575-lockup-reset-in-stop2-ram-off" in {e["id"] for e in by_id["errata"]}
    rev_u = get_errata(chip="STM32U575ZIT6Q", silicon_revision="U", peripheral="power")
    assert "st-stm32u5-575-lockup-reset-in-stop2-ram-off" not in {e["id"] for e in rev_u["errata"]}
