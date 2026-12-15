"""Checks on the STM32F446xC/xE data from ST ES0298 (data/st/stm32f4)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0298_FILE = DATA_DIR / "st" / "stm32f4" / "errata-es0298.yaml"

pytestmark = pytest.mark.skipif(not ES0298_FILE.is_file(), reason="ES0298 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0298_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0298"]
    assert len(recs) == 83  # limitations in ES0298 Rev 8, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata (Table 4) get no record.
    assert not {"2.8.2", "2.12.6", "2.12.10"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("8", "2025-02-25")
    }
    assert all(list(r.affected_silicon_revisions) == ["A", "1"] for r in recs)
    per = {r.source.section: r.peripheral for r in recs}
    assert per["2.4.1"] == "qspi" and per["2.12.1"] == "i2c" and per["2.18.1"] == "cec"


def test_revisions_share_one_rev_id(real):
    chip = real.find_chip("STM32F446RE")
    assert list(chip.part_numbers) == ["STM32F446xC", "STM32F446xE"]
    # ES0298 Table 2: A and 1 share one merged REV_ID cell.
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("1", "0x1000")]
    assert not chip.revision_map.unverified_fields
    assert resolve_revision(real, chip, "1").name == "1"
    assert real.resolve_revision(chip, "0x1000") is None
    assert {r.name for r in real.revisions_for_id_value(chip, "0x1000")} == {"A", "1"}


def test_f446_queries(real):
    tools = make_query_tools(real)
    qspi = tools["check_before_coding"](
        chip="STM32F446ZE", peripheral="qspi", silicon_revision="A"
    )
    assert {e["id"] for e in qspi["errata"]} >= {
        "st-stm32f4-446-qspi-extra-data-end-of-read",
        "st-stm32f4-446-qspi-memory-mapped-timeout-hang",
    }
    assert all(e["id"].startswith("st-stm32f4-446-") for e in qspi["errata"])
    # Synonyms from schema/peripherals.yaml give the same answer.
    again = tools["check_before_coding"](
        chip="STM32F446ZE", peripheral="quadspi", silicon_revision="A"
    )
    assert again["count"] == qspi["count"]
    cec = tools["check_before_coding"](
        chip="STM32F446ZE", peripheral="cec", silicon_revision="1"
    )
    assert cec["count"] == 3
