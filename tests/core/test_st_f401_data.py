"""Checks on the STM32F401 data: ES0222 (xB/xC) and ES0299 (xD/xE)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import AmbiguousChipError, load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ST_DIR = DATA_DIR / "st" / "stm32f4"

pytestmark = pytest.mark.skipif(
    not (ST_DIR / "errata-es0222.yaml").is_file()
    or not (ST_DIR / "errata-es0299.yaml").is_file(),
    reason="STM32F401 data absent",
)

# document id -> (revision, date, records in Table 3, a part, its group, id tag)
SHEETS = {
    "ES0222": (
        "9",
        "2025-02-25",
        67,
        "STM32F401RC",
        ["STM32F401xB", "STM32F401xC"],
        "401bc",
    ),
    "ES0299": (
        "6",
        "2025-02-25",
        66,
        "STM32F401RE",
        ["STM32F401xD", "STM32F401xE"],
        "401de",
    ),
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.mark.parametrize("doc", sorted(SHEETS))
def test_sheet_is_complete(real, doc):
    rev, date, count, *_ = SHEETS[doc]
    recs = [r for r in real.records if r.source.document_id == doc]
    assert len(recs) == count
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert "2.6.2" not in sections  # documentation erratum (Table 4)
    assert {r.source.document_revision for r in recs} == {rev}
    assert {str(r.source.date) for r in recs} == {date}
    assert all(list(r.affected_silicon_revisions) == ["A", "1", "Z"] for r in recs)


def test_pb11_erratum_is_only_in_es0222(real):
    pb11 = {r.source.document_id for r in real.records if "pb11" in r.id}
    assert pb11 == {"ES0222"}


@pytest.mark.parametrize("doc", sorted(SHEETS))
def test_rev_ids_from_table_2(real, doc):
    part = SHEETS[doc][3]
    chip = real.find_chip(part)
    assert [r.name for r in chip.revisions] == ["A", "1", "Z"]
    assert real.resolve_revision(chip, "0x1000").name == "A"
    # Table 2 prints 0x1001 for both revision 1 and revision Z.
    assert [r.name for r in real.revisions_for_id_value(chip, "0x1001")] == ["1", "Z"]
    assert real.resolve_revision(chip, "0x1001") is None


@pytest.mark.parametrize(
    ("part", "doc"),
    [
        ("STM32F401CB", "ES0222"),
        ("STM32F401VC", "ES0222"),
        ("STM32F401CD", "ES0299"),
        ("STM32F401VE", "ES0299"),
    ],
)
def test_part_numbers_pick_their_group(real, part, doc):
    assert list(real.find_chip(part).part_numbers) == SHEETS[doc][4]


def test_short_name_lists_both_groups(real):
    with pytest.raises(AmbiguousChipError):
        real.find_chip("STM32F401")
    assert (
        real.find_chip("STM32F407VG").part_numbers
        != real.find_chip("STM32F401RC").part_numbers
    )


@pytest.mark.parametrize("doc", sorted(SHEETS))
def test_f401_gpio_errata_are_found(real, doc):
    part, parts, tag = SHEETS[doc][3:]
    out = make_query_tools(real)["check_before_coding"](chip=part, peripheral="gpio")
    titles = " ".join(e["title"] for e in out["errata"])
    assert "PH1" in titles and "PB5" in titles and "PA0" in titles
    assert out["chip"]["part_numbers"] == parts
    assert all(e["id"].startswith(f"st-stm32f4-{tag}-") for e in out["errata"])
