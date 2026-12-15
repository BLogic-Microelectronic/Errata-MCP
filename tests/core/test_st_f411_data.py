"""Checks on the STM32F411xC/xE data from ST ES0287 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0287_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0287.yaml"

pytestmark = pytest.mark.skipif(not ES0287_FILE.is_file(), reason="ES0287 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0287_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0287"]
    assert len(recs) == 65  # limitations in ES0287 Rev 6, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # ES0287 has no tamper-before-enable erratum (2.8.6) and no PB11 erratum.
    assert not {"2.8.6", "2.2.16", "2.6.2"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2025-02-25")
    }
    assert all(list(r.affected_silicon_revisions) == ["A", "1", "2"] for r in recs)


def test_revisions_share_one_rev_id(real):
    chip = real.find_chip("STM32F411CE")
    assert list(chip.part_numbers) == ["STM32F411xC", "STM32F411xE"]
    # ES0287 Table 2: A, 1 and 2 share one merged REV_ID cell.
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("A", "0x1000"),
        ("1", "0x1000"),
        ("2", "0x1000"),
    ]
    assert not chip.revision_map.unverified_fields
    assert resolve_revision(real, chip, "2").name == "2"
    # One REV_ID for three markings: the value alone cannot pick one.
    assert real.resolve_revision(chip, "0x1000") is None
    assert {r.name for r in real.revisions_for_id_value(chip, "0x1000")} == {"A", "1", "2"}


def test_f411_query(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="STM32F411RE", peripheral="spi", silicon_revision="1"
    )
    assert out["count"] > 0
    assert all(e["id"].startswith("st-stm32f4-411-") for e in out["errata"])
