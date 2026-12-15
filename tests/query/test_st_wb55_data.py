"""Checks on the STM32WB55/STM32WB35 data from ST ES0394 Rev 18 (data/st/stm32wb)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0394_FILE = DATA_DIR / "st" / "stm32wb" / "errata-es0394.yaml"

pytestmark = pytest.mark.skipif(not ES0394_FILE.is_file(), reason="ES0394 data absent")

WB55 = ["STM32WB55Cx", "STM32WB55Rx", "STM32WB55Vx"]
WB35 = ["STM32WB35Cx"]
WB55_ONLY = {
    "2.2.6",
    "2.2.11",
    "2.2.12",
    "2.2.16",
    "2.2.19",
    "2.2.20",
    "2.8.1",
    "2.9.1",
}
FIXED_IN_X = {"2.2.19": ["Y"], "2.2.20": ["Y"], "2.2.21": ["Y", "A"]}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0394_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0394"]
    assert len(recs) == 75
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert "2.13.4" not in sections and "2.17.1" not in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("18", "2026-04-23")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wb-55-")
        sec = r.source.section
        if sec in WB55_ONLY:
            assert list(r.part_numbers) == WB55
        else:
            assert list(r.part_numbers) == WB55 + WB35
        if sec in FIXED_IN_X:
            assert list(r.affected_silicon_revisions) == FIXED_IN_X[sec]
            assert r.fixed_in_revision == "X"
        else:
            assert r.fixed_in_revision is None
    arm = {r.vendor_ref for r in recs if r.vendor_ref}
    assert arm == {"Arm 752770", "Arm 776924", "Arm 838869"}


def test_rev_ids(real):
    wb55 = real.find_chip("STM32WB55RG")
    assert list(wb55.part_numbers) == WB55
    assert [r.name for r in wb55.revisions] == ["Y", "X"]
    assert resolve_revision(real, wb55, "0x2001").name == "Y"
    assert resolve_revision(real, wb55, "0x2003").name == "X"
    wb35 = real.find_chip("STM32WB35CE")
    assert list(wb35.part_numbers) == WB35
    assert [r.name for r in wb35.revisions] == ["A", "X"]
    assert resolve_revision(real, wb35, "0x2001").name == "A"


def test_ldo_hse_glitch_only_wb55_rev_y(real):
    tools = make_core_tools(real)
    rid = "st-stm32wb-55-ldo-hse-glitch-hardfault"
    y = tools["get_errata"](
        chip="STM32WB55RG", peripheral="power", silicon_revision="Y"
    )
    x = tools["get_errata"](
        chip="STM32WB55RG", peripheral="power", silicon_revision="X"
    )
    a = tools["get_errata"](
        chip="STM32WB35CE", peripheral="power", silicon_revision="A"
    )
    assert rid in {e["id"] for e in y["errata"]}
    assert rid not in {e["id"] for e in x["errata"]}
    assert rid not in {e["id"] for e in a["errata"]}


def test_smps_stop_modes_first_revision_of_both_lines(real):
    tools = make_core_tools(real)
    rid = "st-stm32wb-55-smps-only-stop0-run"
    a = tools["get_errata"](
        chip="STM32WB35CE", peripheral="power", silicon_revision="A"
    )
    x = tools["get_errata"](
        chip="STM32WB35CE", peripheral="power", silicon_revision="X"
    )
    assert rid in {e["id"] for e in a["errata"]}
    assert rid not in {e["id"] for e in x["errata"]}


def test_wb55_only_items_not_on_wb35(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32WB35CE", peripheral="clock")
    ids = {e["id"] for e in res["errata"]}
    assert "st-stm32wb-55-pc13-toggling-disturbs-lse" not in ids
    assert "st-stm32wb-55-ph3-toggling-disturbs-lse" in ids


def test_smps_surge_marked_hardware_damage(real):
    rec = next(
        r
        for r in real.records
        if r.id == "st-stm32wb-55-smps-current-surge-mode-change"
    )
    assert rec.impact == "hardware_damage"
