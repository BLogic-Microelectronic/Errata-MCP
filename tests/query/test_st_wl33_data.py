"""Checks on the STM32WL33xx data from ST ES0612 Rev 9 (data/st/stm32wl3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0612_FILE = DATA_DIR / "st" / "stm32wl3" / "errata-es0612.yaml"

pytestmark = pytest.mark.skipif(not ES0612_FILE.is_file(), reason="ES0612 data absent")

PARTS = [
    "STM32WL33C8",
    "STM32WL33CB",
    "STM32WL33CC",
    "STM32WL33K8",
    "STM32WL33KB",
    "STM32WL33KC",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0612_mirrors_es0660(real):
    recs = {
        r.source.section: r for r in real.records if r.source.document_id == "ES0612"
    }
    rk = {r.source.section: r for r in real.records if r.source.document_id == "ES0660"}
    assert set(recs) == set(rk)
    assert len(recs) == 34
    for sec, r in recs.items():
        assert r.id.startswith("st-stm32wl3-33-")
        assert r.family == "stm32wl3"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["Z"]
        assert r.fixed_in_revision is None
        assert (r.source.document_revision, str(r.source.date)) == ("9", "2026-11-04")
        assert r.workaround.status == rk[sec].workaround.status
    assert "PA4 to PA7" in recs["2.2.1"].description_summary


@pytest.mark.parametrize("part", ["STM32WL33CC", "STM32WL33KB"])
def test_chip_and_revisions(real, part):
    chip = real.find_chip(part)
    # ES0612 Table 2 gives B both DIE_IDs for Cx and Kx together (A-024).
    assert [(r.name, tuple(r.id_values())) for r in chip.revisions] == [
        ("B", ("0x120", "0x121")),
        ("Z", ("0x124",)),
    ]
    rmap = next(m for m in real.revision_maps if part in m.part_numbers)
    assert not rmap.unverified_fields
    tools = make_core_tools(real)
    out = tools["get_errata"](chip=part, silicon_revision="Z")["errata"]
    assert "st-stm32wl3-33-subg-cmos-divider-stuck-pll" in {e["id"] for e in out}
