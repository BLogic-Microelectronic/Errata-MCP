"""Checks on the STM32WBA50xx data from ST ES0637 Rev 3 (data/st/stm32wba)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0637_FILE = DATA_DIR / "st" / "stm32wba" / "errata-es0637.yaml"

pytestmark = pytest.mark.skipif(not ES0637_FILE.is_file(), reason="ES0637 data absent")

SECTIONS = [
    "2.1.1",
    *(f"2.2.{i}" for i in range(1, 12)),
    "2.3.1",
    "2.3.2",
    "2.5.1",
    "2.6.1",
    "2.6.2",
    "2.6.3",
    "2.7.1",
    "2.8.1",
    "2.8.2",
    "2.9.1",
    "2.9.2",
    "2.9.3",
    "2.10.1",
    "2.11.1",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0637_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0637"]
    assert sorted(r.source.section for r in recs) == sorted(SECTIONS)
    # Table 4 documentation errata have no record.
    assert not {"2.3.3", "2.4.1"} & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("3", "2025-06-23")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wba-50-")
        assert r.family == "stm32wba"
        assert list(r.part_numbers) == ["STM32WBA50KG"]
        assert list(r.affected_silicon_revisions) == ["B"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_lsi_rtc_workaround_names_lse(real):
    rec = next(
        r
        for r in real.records
        if r.source.document_id == "ES0637" and r.source.section == "2.2.7"
    )
    assert "LSE" in rec.workaround.summary


def test_chip_and_revision(real):
    chip = real.find_chip("STM32WBA50KG")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("B", "0x2000")]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32WBA50KG", silicon_revision="B")["errata"]
    assert len([e for e in out if e["id"].startswith("st-stm32wba-50-")]) == 26
