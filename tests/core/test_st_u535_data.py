"""Checks on the STM32U535xx/STM32U545xx data from ST ES0587 (data/st/stm32u5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0587_FILE = DATA_DIR / "st" / "stm32u5" / "errata-es0587.yaml"

pytestmark = pytest.mark.skipif(not ES0587_FILE.is_file(), reason="ES0587 data absent")

PREFIX = "st-stm32u5-535-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0587"]
    return {r.source.section: r for r in recs}


def test_es0587_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0587"]
    assert len(recs) == 60  # rows of ES0587 Rev 6, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.3", "2.2.13", "2.5.3", "2.11.1"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2026-07-01")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ["STM32U535xx", "STM32U545xx"] for r in recs)


def test_revision_columns(by_section):
    assert list(by_section["2.5.4"].affected_silicon_revisions) == ["Z"]
    assert by_section["2.5.4"].fixed_in_revision == "Y"
    assert list(by_section["2.9.1"].affected_silicon_revisions) == ["Z", "Y"]
    assert by_section["2.9.1"].fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32U545RE")
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001"), ("Y", "0x1003")]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    by_id = get_errata(chip="STM32U535VET6", silicon_revision="0x1001", peripheral="adc")
    by_name = get_errata(chip="STM32U535VET6", silicon_revision="Z", peripheral="adc")
    ids = {e["id"] for e in by_id["errata"]}
    assert ids == {e["id"] for e in by_name["errata"]}
    assert PREFIX + "adc-analog-switch-vdda" in ids
    rev_y = get_errata(chip="STM32U535VET6", silicon_revision="Y", peripheral="adc")
    assert PREFIX + "adc-analog-switch-vdda" not in {e["id"] for e in rev_y["errata"]}
