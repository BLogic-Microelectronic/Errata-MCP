"""Checks on the STM32WB10CC data from ST ES0556 Rev 7 (data/st/stm32wb)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from errata_guard.core import load_dataset
from errata_guard.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0556_FILE = DATA_DIR / "st" / "stm32wb" / "errata-es0557.yaml"

pytestmark = pytest.mark.skipif(not ES0556_FILE.is_file(), reason="ES0556 data absent")

PARTS = ["STM32WB10CC"]
B_ONLY = {"2.7.5"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0557_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0556"]
    assert len(recs) == 54
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Documentation erratum, not a limitation.
    assert "2.12.4" not in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("7", "2025-11-05")
    }
    for r in recs:
        assert r.id.startswith("st-stm32wb-10-")
        assert r.family == "stm32wb"
        assert list(r.part_numbers) == PARTS
        if r.source.section == "2.1.2":
            # The table reader finds no row for this section.
            assert list(r.unverified_fields) == ["affected_silicon_revisions"]
        else:
            assert not r.unverified_fields
        if r.source.section in B_ONLY:
            assert list(r.affected_silicon_revisions) == ["B"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["B", "Z"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    chip = real.find_chip("STM32WB10CC")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("B", "0x2000"),
        ("Z", "0x2001"),
    ]


def test_revision_filter(real):
    tools = make_core_tools(real)

    def ids(rev):
        out = tools["get_errata"](chip="STM32WB10CC", silicon_revision=rev)["errata"]
        return {e["id"] for e in out}

    b, z = ids("B"), ids("Z")
    assert "st-stm32wb-10-offset-out-of-spec-low-vref" in b - z
    assert "st-stm32wb-10-lsi2-jitter-accuracy" in b & z
    assert "st-stm32wb-10-smps-only-stop0-run" not in b | z
