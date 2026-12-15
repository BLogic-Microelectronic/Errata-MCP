"""Checks on the STM32F301x6/x8 (ES0237), STM32F302xD/xE (ES0284) and STM32F398VE
(ES0297) data (data/st/stm32f3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
F3_DIR = DATA_DIR / "st" / "stm32f3"

pytestmark = pytest.mark.skipif(
    not (F3_DIR / "errata-es0237.yaml").is_file(), reason="ES0237 data absent"
)

SHEETS = {
    # document: (revision, date, records, parts, column)
    "ES0237": ("8", "2019-02-28", 39, ["STM32F301x6", "STM32F301x8"], "Z"),
    "ES0284": ("5", "2018-12-17", 27, ["STM32F302xD", "STM32F302xE"], "Y"),
    "ES0297": ("5", "2018-12-17", 29, ["STM32F398VE"], "Y"),
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.mark.parametrize("doc", sorted(SHEETS))
def test_sheet_is_complete(real, doc):
    rev, date, count, parts, col = SHEETS[doc]
    recs = [r for r in real.records if r.source.document_id == doc]
    assert len(recs) == count
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+(\.\d+)?", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {(rev, date)}
    # One status column, so nothing is fixed yet.
    assert all(list(r.affected_silicon_revisions) == [col] for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)
    assert all(list(r.part_numbers) == parts for r in recs)


@pytest.mark.parametrize("doc", ["ES0284", "ES0297"])
def test_section_2_3_is_the_only_unverified_record(real, doc):
    marked = [r for r in real.records if r.source.document_id == doc and r.unverified_fields]
    assert [(r.source.section, list(r.unverified_fields)) for r in marked] == [
        ("2.3", ["affected_silicon_revisions"])
    ]


@pytest.mark.parametrize(
    "chip_name,group,revs",
    [
        ("STM32F301K6", ("STM32F301x6", "STM32F301x8"), [("Z", "0x1001")]),
        ("STM32F301R8", ("STM32F301x6", "STM32F301x8"), [("Z", "0x1001")]),
        ("STM32F302RD", ("STM32F302xD", "STM32F302xE"), [("Y", None)]),
        ("STM32F302ZE", ("STM32F302xD", "STM32F302xE"), [("Y", None)]),
        ("STM32F398VE", ("STM32F398VE",), [("Y", "0x1003")]),
    ],
)
def test_revision_maps(real, chip_name, group, revs):
    chip = real.find_chip(chip_name)
    assert tuple(chip.part_numbers) == group
    assert [(r.name, r.id_value) for r in chip.revisions] == revs
    assert resolve_revision(real, chip, revs[0][0]).name == revs[0][0]


def test_neighbours_keep_their_own_maps(real):
    assert tuple(real.find_chip("STM32F302R8").part_numbers) == ("STM32F302x6", "STM32F302x8")
    assert tuple(real.find_chip("STM32F303VE").part_numbers) == ("STM32F303xD", "STM32F303xE")


def test_fmc_answer_for_f302de(real):
    check = make_query_tools(real)["check_before_coding"]
    ids = {e["id"] for e in check(chip="STM32F302VE", peripheral="fsmc", silicon_revision="Y")["errata"]}
    assert "st-stm32f3-302de-bank-switch-async-write-hang" in ids
    # The F303xD/xE and F398VE records stay on their own parts.
    assert not any(i.startswith(("st-stm32f3-3de-", "st-stm32f3-398-")) for i in ids)


def test_tim20_only_on_f398(real):
    ids = {r.id for r in real.records if r.source.document_id in ("ES0284", "ES0297")}
    assert "st-stm32f3-398-tim20-brk2-follows-compx-out" in ids
    assert not any("tim20" in i for i in ids if i.startswith("st-stm32f3-302de-"))
