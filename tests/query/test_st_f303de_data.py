"""Checks on the STM32F303xD/xE data from ST ES0261 Rev 5."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0261_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0261.yaml"

pytestmark = pytest.mark.skipif(not ES0261_FILE.is_file(), reason="ES0261 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0261"]


def test_es0261_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 29
    for r in recs:
        assert r.id.startswith("st-stm32f3-3de-")
        assert list(r.part_numbers) == ["STM32F303xD", "STM32F303xE"]
        assert list(r.affected_silicon_revisions) == ["Y"]
        assert r.fixed_in_revision is None
        assert (r.source.document_revision, str(r.source.date)) == ("5", "2018-12-18")
    unverified = {r.source.section for r in recs if r.unverified_fields}
    assert unverified == {"2.3"}


def test_chip_and_separation(real):
    chip = real.find_chip("STM32F303RET6")
    assert [rev.name for rev in chip.revision_map.revisions] == ["Y"]
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32F303RET6")["errata"]
    }
    assert len(ids) == 29
    assert all(i.startswith("st-stm32f3-3de-") for i in ids)
    other = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32F303RCT6")["errata"]
    }
    assert not any(i.startswith("st-stm32f3-3de-") for i in other)
