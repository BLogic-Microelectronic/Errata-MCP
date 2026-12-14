"""Checks on the STM32F745xx/STM32F746xx data from ST ES0290 Rev 7 (data/st/stm32f7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from errata_guard.core import SharedRevisionValueError, load_dataset, resolve_revision
from errata_guard.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0290_FILE = DATA_DIR / "st" / "stm32f7" / "errata-es0290.yaml"

pytestmark = pytest.mark.skipif(not ES0290_FILE.is_file(), reason="ES0290 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0290_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0290"]
    assert len(recs) == 36
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2019-07-18")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f7-74x-")
        assert list(r.part_numbers) == ["STM32F745xx", "STM32F746xx"]
        assert list(r.affected_silicon_revisions) == ["Z", "1"]
        assert r.fixed_in_revision is None
    assert {r.vendor_ref for r in recs if r.vendor_ref} == {"Arm 1259864"}


def test_rev_ids(real):
    chip = real.find_chip("STM32F746NG")
    assert list(chip.part_numbers) == ["STM32F745xx", "STM32F746xx"]
    assert [r.name for r in chip.revisions] == ["Z", "1"]
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1001")


def test_ethernet_query(real):
    tools = make_core_tools(real)
    out = tools["get_errata"](
        chip="STM32F746ZG", peripheral="eth", silicon_revision="1"
    )
    assert out["count"] == 5
    assert all(e["id"].startswith("st-stm32f7-74x-") for e in out["errata"])
