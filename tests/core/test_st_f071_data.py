"""Checks on the STM32F071x8/xB data from ST ES0234 (data/st/stm32f0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DATA_FILE = DATA_DIR / "st" / "stm32f0" / "errata-es0234.yaml"

pytestmark = pytest.mark.skipif(not DATA_FILE.is_file(), reason="ES0234 data absent")

PREFIX = "st-stm32f0-071-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    recs = [r for r in real.records if r.source.document_id == "ES0234"]
    return {r.source.section: r for r in recs}


def test_es0234_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0234"]
    assert len(recs) == 53  # rows of ES0234 Rev 5, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {'2.9.2', '2.8.1', '2.4.2', '2.12.6', '2.14.5'} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("5", "2020-11-27")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)
    assert all(list(r.part_numbers) == ['STM32F071x8', 'STM32F071xB'] for r in recs)


def test_revision_columns(by_section):
    # Table 3 columns: Rev. Z, Rev. B, Rev. Y/1/2.
    rec = by_section["2.3.1"]  # I2C filter on PB9, PB10, PB14
    assert list(rec.affected_silicon_revisions) == ["Z", "B"]
    assert rec.fixed_in_revision == "Y"
    spi = [r for r in by_section.values() if r.id == PREFIX + "spi-bsy-stays-high-when-disabled"][0]
    assert list(spi.affected_silicon_revisions) == ['Z', 'B', 'Y', '1', '2']
    assert spi.fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32F071CB")
    assert [(r.name, r.id_value) for r in chip.revisions] == [('Z', '0x1001'), ('B', '0x2000'), ('Y', '0x2001'), ('1', '0x2001'), ('2', '0x2001')]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    rid = PREFIX + "i2c-filter-on-pb9-pb10-pb14"
    early = get_errata(chip="STM32F071CBT6", silicon_revision="0x2000", peripheral="gpio")
    assert rid in {e["id"] for e in early["errata"]}
    later = get_errata(chip="STM32F071CBT6", silicon_revision="0x2001", peripheral="gpio")
    assert rid not in {e["id"] for e in later["errata"]}
