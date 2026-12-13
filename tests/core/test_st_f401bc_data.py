"""Checks on the STM32F401xB/C data from ST ES0222 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from errata_guard.core import load_dataset
from errata_guard.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0222_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0222.yaml"

pytestmark = pytest.mark.skipif(not ES0222_FILE.is_file(), reason="ES0222 data absent")

ES0222_RECORDS = 67  # limitations in ES0222 Rev 9, Table 3


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def es0222(real):
    return [r for r in real.records if r.source.document_id == "ES0222"]


@pytest.fixture(scope="module")
def f401(real):
    return real.find_chip("STM32F401RC")


def test_es0222_is_complete(es0222):
    assert len(es0222) == ES0222_RECORDS
    sections = [r.source.section for r in es0222]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert "2.6.2" not in sections  # documentation erratum (Table 4)
    assert {r.source.document_revision for r in es0222} == {"9"}
    assert {str(r.source.date) for r in es0222} == {"2025-02-25"}


def test_every_record_affects_all_three_revisions(es0222):
    assert all(list(r.affected_silicon_revisions) == ["A", "1", "Z"] for r in es0222)


@pytest.mark.parametrize(
    "part", ["STM32F401CB", "STM32F401RB", "STM32F401VC", "STM32F401CC"]
)
def test_part_numbers_resolve_to_the_f401bc_map(real, f401, part):
    assert real.find_chip(part).key == f401.key


def test_f401bc_is_not_the_f405_group(real, f401):
    assert real.find_chip("STM32F407VG").key != f401.key


def test_rev_ids_from_table_2(real, f401):
    assert [r.name for r in f401.revisions] == ["A", "1", "Z"]
    assert real.resolve_revision(f401, "0x1000").name == "A"
    # Table 2 prints 0x1001 for both revision 1 and revision Z.
    assert [r.name for r in real.revisions_for_id_value(f401, "0x1001")] == ["1", "Z"]
    assert real.resolve_revision(f401, "0x1001") is None


def test_f401_only_errata_are_found(real):
    tools = make_query_tools(real)
    gpio = tools["check_before_coding"](chip="STM32F401RC", peripheral="gpio")
    titles = " ".join(e["title"] for e in gpio["errata"])
    assert "PH1" in titles and "PB5" in titles and "PA0" in titles
    assert gpio["chip"]["part_numbers"] == ["STM32F401xB", "STM32F401xC"]
    assert all(e["id"].startswith("st-stm32f4-401bc-") for e in gpio["errata"])
