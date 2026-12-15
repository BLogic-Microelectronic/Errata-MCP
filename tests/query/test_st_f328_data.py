"""Checks on the STM32F328C8 data from ST ES0260 Rev 9."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0260_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0260.yaml"

pytestmark = pytest.mark.skipif(not ES0260_FILE.is_file(), reason="ES0260 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0260"]


def test_es0260_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 29
    for r in recs:
        assert r.id.startswith("st-stm32f3-328-")
        assert list(r.part_numbers) == ["STM32F328C8"]
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None
        assert (r.source.document_revision, str(r.source.date)) == ("9", "2021-08-26")
    assert not any(r.unverified_fields for r in recs)
    by_sec = {r.source.section: r for r in recs}
    assert by_sec["2.6.1"].workaround.status == "none"
    assert by_sec["2.6.2"].workaround.status == "none"


def test_chip_and_separation(real):
    chip = real.find_chip("STM32F328C8T6")
    assert [rev.name for rev in chip.revision_map.revisions] == ["Z"]
    tools = make_core_tools(real)
    ids = {e["id"] for e in tools["get_errata"](chip="STM32F328C8T6")["errata"]}
    assert len(ids) == 29
    assert all(i.startswith("st-stm32f3-328-") for i in ids)
    other = {e["id"] for e in tools["get_errata"](chip="STM32F303C8T6")["errata"]}
    assert not any(i.startswith("st-stm32f3-328-") for i in other)
