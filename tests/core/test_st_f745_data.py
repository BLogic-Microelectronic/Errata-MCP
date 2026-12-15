"""Checks on the STM32F745/F746/F756/F750 data from ST ES0290 Rev 7 (data/st/stm32f7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0290_FILE = DATA_DIR / "st" / "stm32f7" / "errata-es0290.yaml"

pytestmark = pytest.mark.skipif(not ES0290_FILE.is_file(), reason="ES0290 data absent")

PARTS = ["STM32F745xx", "STM32F746xx", "STM32F756xx", "STM32F750x8"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0290_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0290"]
    assert len(recs) == 36  # rows of ES0290 Rev 7, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {("7", "2019-07-18")}
    for r in recs:
        assert r.id.startswith("st-stm32f7-74x-")
        assert list(r.part_numbers) == PARTS
        # Table 3 has one column for marking codes Z and 1.
        assert list(r.affected_silicon_revisions) == ["Z", "1"]
        assert r.fixed_in_revision is None
    assert {r.vendor_ref for r in recs if r.vendor_ref} == {"Arm 1259864"}


@pytest.mark.parametrize("chip_name", ["STM32F746NG", "STM32F745VE", "STM32F756ZG", "STM32F750N8"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("Z", "0x1001"), ("1", "0x1001")]
    assert resolve_revision(real, chip, "1").name == "1"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1001")


def test_ethernet_query(real):
    out = make_core_tools(real)["get_errata"](chip="STM32F746ZG", peripheral="eth", silicon_revision="1")
    assert out["count"] == 5
    assert all(e["id"].startswith("st-stm32f7-74x-") for e in out["errata"])
