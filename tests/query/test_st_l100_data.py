"""Checks on the STM32L100 value line data from ST ES0578 Rev 1."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0578_FILE = DATA_DIR / "st" / "stm32l100" / "errata-es0578.yaml"

pytestmark = pytest.mark.skipif(not ES0578_FILE.is_file(), reason="ES0578 data absent")

PLAIN = ["STM32L100C6", "STM32L100R8", "STM32L100RB"]
RC = ["STM32L100RC"]
SUFFIX_A = ["STM32L100C6-A", "STM32L100R8-A", "STM32L100RB-A"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real, family):
    return [
        r
        for r in real.records
        if r.source.document_id == "ES0578" and r.family == family
    ]


def test_es0578_is_complete(real):
    plain, a = _recs(real, "stm32l100"), _recs(real, "stm32l100a")
    assert (len(plain), len(a)) == (67, 54)
    for r in plain + a:
        assert (r.source.document_revision, str(r.source.date)) == ("1", "2022-03-29")
        assert r.fixed_in_revision is None
        assert not r.unverified_fields
    for r in plain:
        assert r.id.startswith("st-stm32l100-")
        assert set(r.part_numbers) <= set(PLAIN + RC)
        assert list(r.affected_silicon_revisions) == ["V"]
    for r in a:
        assert r.id.startswith("st-stm32l100a-")
        assert list(r.part_numbers) == SUFFIX_A
        assert list(r.affected_silicon_revisions) == ["Y"]


def test_part_groups(real):
    by = {r.source.section: r for r in _recs(real, "stm32l100")}
    assert list(by["2.2.7"].part_numbers) == RC
    assert list(by["2.2.1"].part_numbers) == PLAIN
    assert list(by["2.2.5"].part_numbers) == PLAIN + RC
    assert "2.9.6" not in by
    assert "2.9.6" in {r.source.section for r in _recs(real, "stm32l100a")}


def test_chips(real):
    assert (
        real.find_chip("STM32L100RCT6").revision_map.revisions[0].id_value == "0x10F8"
    )
    assert (
        real.find_chip("STM32L100RBT6").revision_map.revisions[0].id_value == "0x1078"
    )
    assert (
        real.find_chip("STM32L100RB-A").revision_map.revisions[0].id_value == "0x1038"
    )
    ids = {
        e["id"]
        for e in make_core_tools(real)["get_errata"](chip="STM32L100RCT6")["errata"]
    }
    assert any(i.endswith("rdp-level0-rewrite-mass-erase") for i in ids)
    assert not any(i.startswith("st-stm32l100a-") for i in ids)
