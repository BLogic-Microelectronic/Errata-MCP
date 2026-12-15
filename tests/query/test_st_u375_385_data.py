"""Checks on the STM32U375/U385 data from ST ES0626 Rev 3 (data/st/stm32u3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0626_FILE = DATA_DIR / "st" / "stm32u3" / "errata-es0626.yaml"

pytestmark = pytest.mark.skipif(not ES0626_FILE.is_file(), reason="ES0626 data absent")

PARTS = ["STM32U375xE", "STM32U375xG", "STM32U385xG"]
Z_ONLY = {"2.2.10", "2.2.13", "2.2.14", "2.2.16", "2.2.20", "2.8.1"}
X_ONLY = {"2.2.12", "2.2.15"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0626_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0626"]
    assert len(recs) == 69
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    # Table 4 documentation errata have no record.
    for doc in ("2.2.18", "2.2.19", "2.3.1", "2.4.10", "2.6.12", "2.7.2", "2.9.2"):
        assert doc not in sections
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("3", "2026-07-24")
    }
    for r in recs:
        assert r.id.startswith("st-stm32u3-375-385-")
        assert r.family == "stm32u3"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields
        if r.source.section in Z_ONLY:
            assert list(r.affected_silicon_revisions) == ["Z"]
            assert r.fixed_in_revision == "X"
        elif r.source.section in X_ONLY:
            assert list(r.affected_silicon_revisions) == ["X"]
            assert r.fixed_in_revision is None
        else:
            assert list(r.affected_silicon_revisions) == ["Z", "X"]
            assert r.fixed_in_revision is None


def test_chip_and_revisions(real):
    for part in ("STM32U375VG", "STM32U375KE", "STM32U385CG"):
        chip = real.find_chip(part)
        assert list(chip.part_numbers) == PARTS
        assert [(r.name, r.id_value) for r in chip.revisions] == [
            ("Z", "0x1001"),
            ("X", "0x1007"),
        ]


def test_revision_filter(real):
    tools = make_core_tools(real)
    z = {
        e["id"]
        for e in tools["get_errata"](chip="STM32U385RG", silicon_revision="Z")["errata"]
    }
    x = {
        e["id"]
        for e in tools["get_errata"](chip="STM32U385RG", silicon_revision="X")["errata"]
    }
    assert "st-stm32u3-375-385-tsc-pa15-pb15-no-sampling-cap" in z - x
    assert "st-stm32u3-375-385-lse-bypass-digital-only" in x - z
