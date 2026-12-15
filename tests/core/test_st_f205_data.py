"""Checks on the STM32F205/207 and STM32F215/217 data from ST ES0005 (data/st/stm32f2)."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.query import make_query_tools

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
ES0005_FILE = DATA_DIR / "st" / "stm32f2" / "errata-es0005.yaml"

pytestmark = pytest.mark.skipif(not ES0005_FILE.is_file(), reason="ES0005 data absent")

PARTS = ["STM32F205xx", "STM32F207xx", "STM32F215xx", "STM32F217xx"]
REVS = ["Y", "X", "1", "V", "2", "3", "4", "5"]
PREFIX = "st-stm32f2-205-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0005_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0005"]
    # 67 rows of Table 4 (2.3.1 is a documentation erratum) plus 2.7.1, which
    # section 2 describes but the table leaves out.
    assert len(recs) == 68
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert "2.3.1" not in sections and "2.7.1" in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("12", "2026-07-22")
    }
    for r in recs:
        assert r.id.startswith(PREFIX)
        assert r.family == "stm32f2"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == REVS
        assert r.fixed_in_revision is None
    assert [r.source.section for r in recs if r.unverified_fields] == ["2.7.1"]


@pytest.mark.parametrize("chip_name", ["STM32F207ZG", "STM32F205RB", "STM32F217IG", "STM32F215VE"])
def test_revisions(real, chip_name):
    chip = real.find_chip(chip_name)
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == REVS
    # ES0005 prints no REV_ID; the values come from RM0033 section 32.6.1.
    assert [r.id_value for r in chip.revisions] == [
        "0x2001", "0x2003", "0x2007", "0x200F", "0x201F", "0x201F", "0x203F", "0x203F"
    ]
    assert not chip.revision_map.unverified_fields
    assert chip.revision_map.device_id == "0x411"
    assert chip.revision_map.id_value_source.document_id == "RM0033"
    assert resolve_revision(real, chip, "V").name == "V"
    assert resolve_revision(real, chip, "0x200F").name == "V"
    # RM0033 gives one value to revisions 2 and 3, and one to 4 and 5.
    assert {r.name for r in real.revisions_for_id_value(chip, "0x201F")} == {"2", "3"}


def test_ethernet_answer(real):
    tools = make_query_tools(real)
    ids = {e["id"] for e in tools["check_before_coding"](chip="STM32F207ZG", peripheral="ethernet")["errata"]}
    assert PREFIX + "mco-pll-clock-phy-jitter" in ids
    assert PREFIX + "ethernet-auto-pause-not-supported" in ids
    assert not any(i.startswith("st-stm32f4-") for i in ids)


def _st_table():
    spec = importlib.util.spec_from_file_location("st_table_f205", ROOT / "importers" / "st" / "st_table.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_older_table_drops_documentation_rows():
    text = "\n".join(
        [
            "Table 4. Summary of silicon limitations",
            "                   Links to silicon limitations                  Revision Y",
            "Section 2.2: IWDG",
            "        Section 2.2.1: RVU and PVU flags are not reset in STOP mode      A",
            "Section 2.3: RTC        Section 2.3.1: Setting GPIO properties of PC13 used as RTC_ALARM",
            "                                                                          D",
            "peripheral limitation   open-drain output",
            "        Section 2.4.1: SMBus standard not fully supported                A",
            "        Section 2.4.2: Some documentation item                           D",
            "2.1       System limitations",
        ]
    )
    assert _st_table().limitations(text) == {"2.2.1": ["A"], "2.4.1": ["A"]}
