"""Checks on the STM32G491xx/4A1xx data from ST ES0523 (data/st/stm32g4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0523_FILE = DATA_DIR / "st" / "stm32g4" / "errata-es0523.yaml"

pytestmark = pytest.mark.skipif(not ES0523_FILE.is_file(), reason="ES0523 data absent")

PARTS = ["STM32G491xx", "STM32G4A1xx"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0523_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0523"]
    assert len(recs) == 57  # rows of ES0523 Rev 7, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2026-11-02")
    }
    for r in recs:
        assert r.id.startswith("st-stm32g4-491-")
        assert list(r.part_numbers) == PARTS
        if r.source.section == "2.6.8":
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "Z"]
            assert r.fixed_in_revision is None


@pytest.mark.parametrize("chip_name", ["STM32G491RE", "STM32G491KC", "STM32G4A1VE"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("Z", "0x1001")]
    assert real.resolve_revision(chip, "0x1001").name == "Z"
    assert resolve_revision(real, chip, "A").name == "A"


def test_adc_answer_depends_on_revision(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {
        rev: {
            e["id"]
            for e in check(chip="STM32G491RE", peripheral="adc", silicon_revision=rev)["errata"]
        }
        for rev in ("A", "Z")
    }
    assert "st-stm32g4-491-channel0-converted-instead" in ids["A"] - ids["Z"]
    assert "st-stm32g4-491-instance-impacts-other-accuracy" in ids["Z"]
    # The G474 and G431 records stay on their own parts.
    assert not any(i.startswith(("st-stm32g4-474-", "st-stm32g4-431-")) for i in ids["A"])
