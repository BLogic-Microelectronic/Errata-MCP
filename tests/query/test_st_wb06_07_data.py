"""Checks on the STM32WB06xC/WB07xC data from ST ES0632 Rev 3 (data/st/stm32wb0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0632_FILE = DATA_DIR / "st" / "stm32wb0" / "errata-es0632.yaml"

pytestmark = pytest.mark.skipif(not ES0632_FILE.is_file(), reason="ES0632 data absent")

PARTS = ["STM32WB06KC", "STM32WB06CC", "STM32WB07KC", "STM32WB07CC"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0632_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0632"]
    assert sorted(r.source.section for r in recs) == [
        "2.2.1",
        "2.2.2",
        "2.2.3",
        "2.3.1",
        "2.4.1",
        "2.5.1",
        "2.6.1",
        "2.6.2",
        "2.6.3",
    ]
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("3", "2026-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wb0-07-")
        assert r.family == "stm32wb0"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["9"]
        assert r.fixed_in_revision is None
        assert not r.unverified_fields


def test_chip_and_revision(real):
    chip = real.find_chip("STM32WB07CC")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("9", "0x120")]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32WB06KC", silicon_revision="9")["errata"]
    assert "st-stm32wb0-07-rtc-interrupt-lost-run-mode" in {e["id"] for e in out}
