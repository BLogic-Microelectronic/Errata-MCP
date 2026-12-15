"""Checks on the STM32F078CB/RB/VB data from ST ES0262 and the STM32F098CC/RC/VC
data from ST ES0283 (data/st/stm32f0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
F078 = DATA_DIR / "st" / "stm32f0" / "errata-es0262.yaml"
F098 = DATA_DIR / "st" / "stm32f0" / "errata-es0283.yaml"

pytestmark = pytest.mark.skipif(
    not (F078.is_file() and F098.is_file()), reason="ES0262/ES0283 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real, doc):
    return [r for r in real.records if r.source.document_id == doc]


@pytest.mark.parametrize(
    "doc, count, rev, date, prefix, parts, revs, docs_errata",
    [
        ("ES0262", 53, "4", "2020-10-12", "st-stm32f0-078-",
         ["STM32F078xB"], ["Y", "1"],
         {"2.4.2", "2.8.1", "2.9.2", "2.12.6", "2.14.5", "2.15.1"}),
        ("ES0283", 43, "4", "2020-10-09", "st-stm32f0-098-",
         ["STM32F098xC"], ["A"],
         {"2.4.2", "2.7.1", "2.8.2", "2.11.2", "2.13.4"}),
    ],
)
def test_sheet_is_complete(real, doc, count, rev, date, prefix, parts, revs, docs_errata):
    recs = _recs(real, doc)
    sections = {r.source.section for r in recs}
    assert len(recs) == count  # rows of Table 2 (summary of device limitations)
    assert len(sections) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata (Table 3) are not limitations and have no record.
    assert not docs_errata & sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {(rev, date)}
    assert all(r.id.startswith(prefix) for r in recs)
    assert all(list(r.part_numbers) == parts for r in recs)
    # One status column: every limitation applies to every listed revision.
    assert all(list(r.affected_silicon_revisions) == revs for r in recs)
    assert all(r.fixed_in_revision is None for r in recs)


def test_rev_ids(real):
    f078 = real.find_chip("STM32F078RBT6")
    assert [(r.name, r.id_value) for r in f078.revisions] == [("Y", "0x2001"), ("1", "0x2001")]
    f098 = real.find_chip("STM32F098VCT6")
    assert [(r.name, r.id_value) for r in f098.revisions] == [("A", "0x1000")]


def test_siblings_stay_apart(real):
    # The 1.8 V parts do not resolve to the STM32F072/F091 groups, or back.
    assert "STM32F072xB" in real.find_chip("STM32F072RBT6").part_numbers
    assert "STM32F078RB" not in real.find_chip("STM32F072RBT6").part_numbers
    assert "STM32F091xC" in real.find_chip("STM32F091RCT6").part_numbers
    assert "STM32F098RC" not in real.find_chip("STM32F091RCT6").part_numbers


def test_f078_specific_records(real):
    by_section = {r.source.section: r for r in _recs(real, "ES0262")}
    # 2.7.1 adds the VDDA >= 2 V condition to the shared VREFINT text.
    assert "2 V" in by_section["2.7.1"].description_summary
    # 2.14.3 has no SPI2 remap alternative, unlike ES0223.
    assert not any("SPI2" in s for s in by_section["2.14.3"].workaround.steps)
    # The F078 sheet has no I2C filter (PB9/PB10/PB14) row.
    assert not any("filter" in r.id for r in by_section.values())


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    out = get_errata(chip="STM32F098CCT6", silicon_revision="0x1000", peripheral="can")
    assert "st-stm32f0-098-can-ttcm-not-supported" in {e["id"] for e in out["errata"]}
    out = get_errata(chip="STM32F078CBT6", silicon_revision="0x2001", peripheral="usart")
    assert "st-stm32f0-078-usart4-pc11-no-output" in {e["id"] for e in out["errata"]}
