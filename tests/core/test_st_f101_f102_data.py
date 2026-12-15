"""Checks on the STM32F101 and STM32F102 lines of ST ES096 and ES0340."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
F1_DIR = DATA_DIR / "st" / "stm32f1"

pytestmark = pytest.mark.skipif(
    not (F1_DIR / "revisions-stm32f102md.yaml").is_file(), reason="F102 data absent"
)

F102 = ["A", "Y", "X", "1", "2", "3"]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_f101_md_shares_the_f103_map(real):
    f101 = real.find_chip("STM32F101C8")
    assert f101.part_numbers == real.find_chip("STM32F103CB").part_numbers
    recs = real.records_for_chip(f101)
    assert len(recs) == 59
    assert {r.source.document_id for r in recs} == {"ES096"}


def test_f102_has_its_own_revisions(real):
    chip = real.find_chip("STM32F102CB")
    assert list(chip.part_numbers) == ["STM32F102x8", "STM32F102xB"]
    assert [r.name for r in chip.revisions] == F102
    assert resolve_revision(real, chip, "0x0000").name == "A"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x2003")
    recs = real.records_for_chip(chip)
    assert len(recs) == 59
    for r in recs:
        assert set(r.affected_silicon_revisions) & set(F102), r.id


def test_f101_hd_shares_the_es0340_map(real):
    f101 = real.find_chip("STM32F101RE")
    assert f101.part_numbers == real.find_chip("STM32F103RE").part_numbers
    recs = real.records_for_chip(f101)
    assert len(recs) == 76
    assert {r.source.document_id for r in recs} == {"ES0340"}
