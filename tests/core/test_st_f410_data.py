"""Checks on the STM32F410x8/xB data from ST ES0325 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0325_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0325.yaml"

pytestmark = pytest.mark.skipif(not ES0325_FILE.is_file(), reason="ES0325 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0325_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0325"]
    assert len(recs) == 58  # limitations in ES0325 Rev 7, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert not {"2.5.2", "2.9.6", "2.9.10"} & set(sections)  # Table 4
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2025-02-14")
    }
    # Table 3 has columns A, 1 and Z, and every row marks all three.
    assert all(list(r.affected_silicon_revisions) == ["A", "1", "Z"] for r in recs)
    assert all(list(r.part_numbers) == ["STM32F410x8", "STM32F410xB"] for r in recs)


def test_revisions(real):
    chip = real.find_chip("STM32F410RB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("A", "0x1000"),
        ("1", "0x1000"),
        ("Z", None),
    ]
    # Table 2 does not list Z, so the map is marked unverified.
    assert "revisions" in chip.revision_map.unverified_fields
    assert real.resolve_revision(chip, "0x1000") is None
    assert resolve_revision(real, chip, "1").name == "1"


def test_f410_query(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="STM32F410CB", peripheral="i2c", silicon_revision="A"
    )
    assert out["count"] > 0
    assert all(e["id"].startswith("st-stm32f4-410-") for e in out["errata"])
