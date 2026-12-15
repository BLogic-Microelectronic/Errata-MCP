"""Checks on the STM32F378xx data from ST ES0230 Rev 4."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0230_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0230.yaml"

pytestmark = pytest.mark.skipif(not ES0230_FILE.is_file(), reason="ES0230 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0230"]


def test_es0230_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 30
    for r in recs:
        assert r.id.startswith("st-stm32f3-378-")
        assert list(r.part_numbers) == ["STM32F378xC"]
        assert list(r.affected_silicon_revisions) == ["B"]
        assert r.fixed_in_revision is None
        assert (r.source.document_revision, str(r.source.date)) == ("4", "2016-12-08")
    assert not any(r.unverified_fields for r in recs)


def test_chip_and_separation(real):
    chip = real.find_chip("STM32F378RCT6")
    assert [rev.name for rev in chip.revision_map.revisions] == ["B"]
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32F378RCT6")["errata"]
    }
    assert len(ids) == 30
    assert all(i.startswith("st-stm32f3-378-") for i in ids)
    other = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32F303RCT6")["errata"]
    }
    assert not any(i.startswith("st-stm32f3-378-") for i in other)
