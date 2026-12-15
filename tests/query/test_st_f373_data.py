"""Checks on the STM32F373xx data from ST ES0189 Rev 6."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0189_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0189.yaml"

pytestmark = pytest.mark.skipif(not ES0189_FILE.is_file(), reason="ES0189 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0189"]


def test_es0261_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 31
    for r in recs:
        assert r.id.startswith("st-stm32f3-373-")
        assert list(r.part_numbers) == ["STM32F373x8", "STM32F373xB", "STM32F373xC"]
        assert list(r.affected_silicon_revisions) == ["B"]
        assert r.fixed_in_revision is None
        assert (r.source.document_revision, str(r.source.date)) == ("6", "2016-12-07")
    assert not any(r.unverified_fields for r in recs)


def test_chip_and_separation(real):
    chip = real.find_chip("STM32F373RCT6")
    assert [rev.name for rev in chip.revision_map.revisions] == ["B"]
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32F373RCT6")["errata"]
    }
    assert len(ids) == 31
    assert all(i.startswith("st-stm32f3-373-") for i in ids)
    other = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32F303RCT6")["errata"]
    }
    assert not any(i.startswith("st-stm32f3-373-") for i in other)
