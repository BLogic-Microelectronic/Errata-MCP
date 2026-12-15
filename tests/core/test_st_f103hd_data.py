"""Checks on the STM32F103xC/D/E data from ST ES0340 (data/st/stm32f1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import (
    AmbiguousChipError,
    SharedRevisionValueError,
    load_dataset,
    resolve_revision,
)
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0340_FILE = DATA_DIR / "st" / "stm32f1" / "errata-es0340.yaml"

pytestmark = pytest.mark.skipif(not ES0340_FILE.is_file(), reason="ES0340 data absent")

ALL = ["Z", "1", "Y", "2", "3", "X"]
PREFIX = "st-stm32f1-103hd-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0340_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0340"]
    assert len(recs) == 76  # rows of Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata and the repeated sections have no record.
    skipped = {"2.4.2", "2.7.2", "2.7.8", "2.7.9", "2.7.10", "2.7.11", "2.8.4", "2.8.5"}
    assert not skipped & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("17", "2022-06-28")
    }
    for r in recs:
        expected = ["Z"] if r.source.section == "2.11.3" else ALL
        assert list(r.affected_silicon_revisions) == expected, r.id
        assert r.id.startswith(PREFIX)


def test_rev_ids_and_names(real):
    chip = real.find_chip("STM32F103ZE")
    assert list(chip.part_numbers) == [
        "STM32F101xC",
        "STM32F101xD",
        "STM32F101xE",
        "STM32F103xC",
        "STM32F103xD",
        "STM32F103xE",
    ]
    assert [r.name for r in chip.revisions] == ALL
    assert resolve_revision(real, chip, "0x1001").name == "Z"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1003")
    assert real.find_chip("STM32F103RB").part_numbers != chip.part_numbers
    with pytest.raises(AmbiguousChipError):
        real.find_chip("STM32F103")


def test_sdio_and_fsmc_queries(real):
    tools = make_query_tools(real)
    sdio = tools["check_before_coding"](
        chip="STM32F103VE", peripheral="sdio", silicon_revision="Y"
    )
    sdio_ids = {e["id"] for e in sdio["errata"]}
    own = {
        r.id for r in real.records if r.id.startswith(PREFIX) and r.peripheral == "sdio"
    }
    assert len(own) == 6 and own <= sdio_ids
    spi_z = tools["check_before_coding"](
        chip="STM32F103VE", peripheral="spi", silicon_revision="Z"
    )
    spi_y = tools["check_before_coding"](
        chip="STM32F103VE", peripheral="spi", silicon_revision="Y"
    )
    assert {e["id"] for e in spi_z["errata"]} - {e["id"] for e in spi_y["errata"]} == {
        PREFIX + "spi2-i2s2-slave-tx-rx"
    }
