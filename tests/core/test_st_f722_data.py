"""Checks on the STM32F722/F723/F732/F733/F730 data from ST ES0360 Rev 5 (data/st/stm32f7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0360_FILE = DATA_DIR / "st" / "stm32f7" / "errata-es0360.yaml"

pytestmark = pytest.mark.skipif(not ES0360_FILE.is_file(), reason="ES0360 data absent")

PARTS = ["STM32F722xx", "STM32F723xx", "STM32F732xx", "STM32F733xx", "STM32F730x8"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0360_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0360"]
    assert len(recs) == 26  # rows of ES0360 Rev 5, Table 3
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {("5", "2020-02-05")}
    for r in recs:
        assert r.id.startswith("st-stm32f7-72x-")
        assert list(r.part_numbers) == PARTS
        # Table 3 has one column for marking codes A and 1.
        assert list(r.affected_silicon_revisions) == ["A", "1"]
        assert r.fixed_in_revision is None


@pytest.mark.parametrize("chip_name", ["STM32F722RE", "STM32F723ZC", "STM32F733IE", "STM32F730R8"])
def test_rev_ids(real, chip_name):
    chip = real.find_chip(chip_name)
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000"), ("1", "0x1000")]
    assert resolve_revision(real, chip, "A").name == "A"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1000")


def test_flash_pcrop_record(real):
    out = make_core_tools(real)["get_errata"](chip="STM32F732VE", peripheral="flash", silicon_revision="A")
    assert [e["id"] for e in out["errata"]] == ["st-stm32f7-72x-pcrop-unprotected-rdp-regression"]
    # No Ethernet MAC on these parts, and ES0360 lists no Ethernet errata.
    eth = make_core_tools(real)["get_errata"](chip="STM32F722ZE", peripheral="eth", silicon_revision="1")
    assert eth["count"] == 0
