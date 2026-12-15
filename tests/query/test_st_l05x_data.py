"""Checks on the STM32L05x/L06x data from ST ES0251 Rev 6 (data/st/stm32l0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0251_FILE = DATA_DIR / "st" / "stm32l0" / "errata-es0251.yaml"

pytestmark = pytest.mark.skipif(not ES0251_FILE.is_file(), reason="ES0251 data absent")

PARTS = ["STM32L051xx", "STM32L052xx", "STM32L053xx", "STM32L062xx", "STM32L063xx"]
ALL = ["A", "Z", "Y", "1", "P", "Q", "X"]
FIXED_IN_Z = {"2.1.1", "2.1.2", "2.1.3", "2.2.2", "2.2.3", "2.4.5"}
FIXED_IN_Y = {"2.1.5", "2.1.6", "2.2.4", "2.4.6", "2.6.2"}
FIXED_IN_1 = {"2.1.7", "2.1.9"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0251_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0251"]
    assert len(recs) == 72
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2024-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l0-05x-")
        assert list(r.part_numbers) == PARTS
        sec = r.source.section
        if sec in FIXED_IN_Z:
            assert (list(r.affected_silicon_revisions), r.fixed_in_revision) == (
                ["A"],
                "Z",
            )
        elif sec in FIXED_IN_Y:
            assert (list(r.affected_silicon_revisions), r.fixed_in_revision) == (
                ["A", "Z"],
                "Y",
            )
        elif sec in FIXED_IN_1:
            assert (list(r.affected_silicon_revisions), r.fixed_in_revision) == (
                ["A", "Z", "Y"],
                "1",
            )
        else:
            assert list(r.affected_silicon_revisions) == ALL
            assert r.fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32L053R8")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ALL
    assert resolve_revision(real, chip, "0x1018").name == "Y"
    assert resolve_revision(real, chip, "0x1000").name == "A"


def test_hsi16_stop_reset_only_on_rev_a(real):
    tools = make_core_tools(real)
    ids_a = {
        e["id"]
        for e in tools["get_errata"](chip="STM32L053R8", silicon_revision="A")["errata"]
    }
    ids_y = {
        e["id"]
        for e in tools["get_errata"](chip="STM32L053R8", silicon_revision="Y")["errata"]
    }
    rid = "st-stm32l0-05x-stop-reset-hsi16-wakeup-clock"
    assert rid in ids_a
    assert rid not in ids_y
