"""Checks on the STM32F358xC data from ST ES0232 Rev 6."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0232_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0232.yaml"

pytestmark = pytest.mark.skipif(not ES0232_FILE.is_file(), reason="ES0232 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0232"]


def test_es0232_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 37
    for r in recs:
        assert r.id.startswith("st-stm32f3-358-")
        assert list(r.part_numbers) == ["STM32F358xC"]
        assert (r.source.document_revision, str(r.source.date)) == ("6", "2022-03-24")
    z_only = [r for r in recs if list(r.affected_silicon_revisions) == ["Z"]]
    assert [r.source.section for r in z_only] == ["2.2.2"]
    assert z_only[0].fixed_in_revision == "Y"
    assert (
        sum(list(r.affected_silicon_revisions) == ["Z", "Y", "1"] for r in recs) == 36
    )
    assert not any(r.unverified_fields for r in recs)


def test_chip_and_separation(real):
    chip = real.find_chip("STM32F358VCT6")
    assert [rev.name for rev in chip.revision_map.revisions] == ["Z", "Y", "1"]
    tools = make_core_tools(real)
    ids = {e["id"] for e in tools["get_errata"](chip="STM32F358VCT6")["errata"]}
    assert len(ids) == 37
    assert all(i.startswith("st-stm32f3-358-") for i in ids)
    other = {e["id"] for e in tools["get_errata"](chip="STM32F303VCT6")["errata"]}
    assert not any(i.startswith("st-stm32f3-358-") for i in other)
