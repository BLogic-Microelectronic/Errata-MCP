"""Checks on the STM32L07x/L08x data from ST ES0292 Rev 8 (data/st/stm32l0)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0292_FILE = DATA_DIR / "st" / "stm32l0" / "errata-es0292.yaml"

pytestmark = pytest.mark.skipif(not ES0292_FILE.is_file(), reason="ES0292 data absent")

PARTS = [
    "STM32L071xx",
    "STM32L072xx",
    "STM32L073xx",
    "STM32L081xx",
    "STM32L082xx",
    "STM32L083xx",
]
ALL = ["A", "B", "1", "P", "Q", "Z"]
FIXED_IN_B = {"2.1.2", "2.1.3", "2.2.1", "2.2.2", "2.2.3", "2.6.2", "2.15.9"}
FIXED_IN_1 = {"2.1.4", "2.1.6", "2.1.8"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0292_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0292"]
    assert len(recs) == 69
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("8", "2024-08-12")
    }
    for r in recs:
        assert r.id.startswith("st-stm32l0-07x-")
        assert list(r.part_numbers) == PARTS
        sec = r.source.section
        if sec in FIXED_IN_B:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "B"
        elif sec in FIXED_IN_1:
            assert list(r.affected_silicon_revisions) == ["A", "B"]
            assert r.fixed_in_revision == "1"
        else:
            assert list(r.affected_silicon_revisions) == ALL
            assert r.fixed_in_revision is None


def test_rev_ids(real):
    chip = real.find_chip("STM32L072CZ")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ALL
    assert resolve_revision(real, chip, "0x1000").name == "A"
    assert resolve_revision(real, chip, "0x2000").name == "B"


def test_shared_rev_id_needs_the_marking(real):
    chip = real.find_chip("STM32L083RZ")
    # Markings 1, P, Q and Z share 0x2008 but carry the same errata, so the
    # lookup either answers one of them or asks for the marking.
    try:
        rev = resolve_revision(real, chip, "0x2008")
    except SharedRevisionValueError:
        return
    assert rev.name in {"1", "P", "Q", "Z"}


def test_stop_wakeup_reset_fixed_in_third_column(real):
    tools = make_core_tools(real)
    rid = "st-stm32l0-07x-i2c-usart-stop-wakeup-reset"
    b = tools["get_errata"](
        chip="STM32L073RZ", peripheral="power", silicon_revision="B"
    )
    z = tools["get_errata"](
        chip="STM32L073RZ", peripheral="power", silicon_revision="Z"
    )
    assert rid in {e["id"] for e in b["errata"]}
    assert rid not in {e["id"] for e in z["errata"]}
