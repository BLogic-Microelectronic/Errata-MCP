"""Checks on the STM32F103x8/B data from ST ES096 (data/st/stm32f1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES096_FILE = DATA_DIR / "st" / "stm32f1" / "errata-es096.yaml"

pytestmark = pytest.mark.skipif(not ES096_FILE.is_file(), reason="ES096 data absent")

ALL = ["A", "B", "Z", "Y", "X", "1", "2", "3"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es096_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES096"]
    assert len(recs) == 59  # 58 rows of Table 3 plus section 2.3.10
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert not {"2.4.2", "2.6.2"} & set(sections)  # documentation errata
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("15", "2022-03-30")
    }
    for r in recs:
        expected = ["A", "B", "Z"] if r.source.section == "2.2.9" else ALL
        assert list(r.affected_silicon_revisions) == expected, r.id
    late = next(r for r in recs if r.source.section == "2.3.10")
    assert "affected_silicon_revisions" in late.unverified_fields


def test_rev_ids(real):
    chip = real.find_chip("STM32F103C8")
    assert list(chip.part_numbers) == [
        "STM32F101x8",
        "STM32F101xB",
        "STM32F103x8",
        "STM32F103xB",
    ]
    assert [r.name for r in chip.revisions] == ALL
    assert resolve_revision(real, chip, "0x2000").name == "B"
    assert resolve_revision(real, chip, "0x2001").name == "Z"
    assert [r.name for r in real.revisions_for_id_value(chip, "0x2003")] == ALL[3:]
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x2003")


def test_compiler_erratum_only_on_early_silicon(real):
    tools = make_query_tools(real)
    early = tools["check_before_coding"](
        chip="STM32F103CB", peripheral="core", silicon_revision="B"
    )
    late = tools["check_before_coding"](
        chip="STM32F103CB", peripheral="core", silicon_revision="Y"
    )
    ids = {e["id"] for e in early["errata"]}
    assert "st-stm32f1-103md-newer-compiler-sequences-unsupported" in ids
    assert ids - {e["id"] for e in late["errata"]} == {
        "st-stm32f1-103md-newer-compiler-sequences-unsupported"
    }
