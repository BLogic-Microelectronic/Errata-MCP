"""Checks on the STM32F101xF/G and STM32F103xF/G data from ST ES0346 (data/st/stm32f1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0346_FILE = DATA_DIR / "st" / "stm32f1" / "errata-es0346.yaml"

pytestmark = pytest.mark.skipif(not ES0346_FILE.is_file(), reason="ES0346 data absent")

PARTS = ["STM32F101xF", "STM32F101xG", "STM32F103xF", "STM32F103xG"]
PREFIX = "st-stm32f1-103xl-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0346_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0346"]
    assert len(recs) == 67  # rows of ES0346 Rev 7, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation errata (Table 4) and the repeated IWDG sections have no record.
    assert not {"2.4.2", "2.7.2", "2.8.3", "2.8.4"} & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2022-07-22")
    }
    for r in recs:
        assert r.id.startswith(PREFIX)
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["1", "A"]
        assert r.fixed_in_revision is None
    assert not any(r.unverified_fields for r in recs)
    mpu = next(r for r in recs if r.source.section == "2.1.7")
    assert mpu.vendor_ref == "Arm 463769"


@pytest.mark.parametrize("chip_name", ["STM32F103ZG", "STM32F101RF", "STM32F103VF"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("1", "0x1000"), ("A", "0x1000")]
    assert resolve_revision(real, chip, "A").name == "A"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1000")


def test_xl_records_stay_on_xl_parts(real):
    tools = make_query_tools(real)
    xl = {e["id"] for e in tools["check_before_coding"](chip="STM32F103ZG", peripheral="sdio")["errata"]}
    assert PREFIX + "cmd53-power-of-two-only" in xl
    assert not any(i.startswith("st-stm32f1-103hd-") for i in xl)
    hd = {e["id"] for e in tools["check_before_coding"](chip="STM32F103ZE", peripheral="sdio")["errata"]}
    assert not any(i.startswith(PREFIX) for i in hd)
