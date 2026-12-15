"""Checks on the STM32L151/L152x6/8/B data from ST ES0125 Rev 16 (data/st/stm32l1)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import AmbiguousChipError, load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0125_FILE = DATA_DIR / "st" / "stm32l1" / "errata-es0125.yaml"

pytestmark = pytest.mark.skipif(not ES0125_FILE.is_file(), reason="ES0125 data absent")

PARTS = [
    "STM32L151x6",
    "STM32L151x8",
    "STM32L151xB",
    "STM32L152x6",
    "STM32L152x8",
    "STM32L152xB",
]
DOC_ERRATA = {"2.2.5", "2.2.7", "2.4.2", "2.7.2", "2.12.7", "2.13.1"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0125"]


def test_es0125_is_complete(real):
    recs = _recs(real)
    assert len(recs) == 71
    assert not DOC_ERRATA & {r.source.section for r in recs}
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("16", "2024-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l1-151-")
        assert r.family == "stm32l1"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields


def test_revision_spans(real):
    by = {r.source.section: r for r in _recs(real)}
    assert list(by["2.2.2"].affected_silicon_revisions) == ["A", "Y"]
    assert by["2.2.2"].fixed_in_revision == "X"
    assert list(by["2.2.4"].affected_silicon_revisions) == ["A", "Y", "X"]
    assert by["2.2.4"].fixed_in_revision == "W"
    assert list(by["2.2.11"].affected_silicon_revisions) == ["W", "1", "V"]
    assert by["2.2.11"].fixed_in_revision is None


def test_chip_groups_stay_apart(real):
    plain = real.find_chip("STM32L151C6T6")
    assert list(plain.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in plain.revisions][-2:] == [
        ("1", "0x1078"),
        ("V", "0x1078"),
    ]
    a = real.find_chip("STM32L151C6-A")
    assert a.part_numbers[0] == "STM32L151x6-A"
    with pytest.raises(AmbiguousChipError):
        real.find_chip("STM32L151C6")
    tools = make_core_tools(real)
    ids = {e["id"] for e in tools["get_errata"](chip="STM32L151C6T6")["errata"]}
    assert "st-stm32l1-151-bootloader-unavailable" in ids
    assert not any(i.startswith("st-stm32l1a-") for i in ids)


def test_resolver_counts_the_suffix(real):
    # "STM32L151C6-A" and "STM32L151C6T6" share the fixed prefix "STM32L151";
    # the "-A" suffix decides.
    from mcu_errata_mcp.core.resolve import resolve_chip

    assert resolve_chip(real, "STM32L151C6-A").family == "stm32l1a"
    assert resolve_chip(real, "STM32L151C6T6").family == "stm32l1"
    with pytest.raises(AmbiguousChipError):
        resolve_chip(real, "STM32L151C6")


def test_resolver_takes_a_stored_pattern_as_is(real):
    from mcu_errata_mcp.core.resolve import resolve_chip

    assert resolve_chip(real, "STM32L151x6").family == "stm32l1"
    assert resolve_chip(real, "STM32L151x6-A").family == "stm32l1a"
