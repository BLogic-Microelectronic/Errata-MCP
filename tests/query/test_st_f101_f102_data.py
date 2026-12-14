"""Checks on the STM32F101 and STM32F102 lines of ST ES096 and ES0340.

Both sheets apply to every line they name, and Table 3 has one column per
silicon revision, so the STM32F103 records name the other lines too (B-118).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from errata_guard.core import SharedRevisionValueError, load_dataset, resolve_revision
from errata_guard.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
F1_DIR = DATA_DIR / "st" / "stm32f1"

pytestmark = pytest.mark.skipif(
    not (F1_DIR / "revisions-stm32f102md.yaml").is_file(), reason="STM32F1 data absent"
)

MD_PARTS = [
    "STM32F101x8",
    "STM32F101xB",
    "STM32F102x8",
    "STM32F102xB",
    "STM32F103x8",
    "STM32F103xB",
]
HD_PARTS = [
    "STM32F101xC",
    "STM32F101xD",
    "STM32F101xE",
    "STM32F103xC",
    "STM32F103xD",
    "STM32F103xE",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _doc(real, doc):
    return [r for r in real.records if r.source.document_id == doc]


def test_every_record_names_all_lines(real):
    for doc, parts, count in (("ES096", MD_PARTS, 59), ("ES0340", HD_PARTS, 76)):
        recs = _doc(real, doc)
        assert len(recs) == count
        for r in recs:
            assert list(r.part_numbers) == parts, r.id


def test_line_revision_maps(real):
    f101 = real.find_chip("STM32F101C8")
    assert list(f101.part_numbers) == ["STM32F101x8", "STM32F101xB"]
    assert [r.name for r in f101.revisions] == ["A", "B", "Z", "Y", "X", "1", "2", "3"]
    assert resolve_revision(real, f101, "0x2001").name == "Z"

    f102 = real.find_chip("STM32F102RB")
    assert list(f102.part_numbers) == ["STM32F102x8", "STM32F102xB"]
    assert [r.name for r in f102.revisions] == ["A", "Y", "X", "1", "2", "3"]
    assert resolve_revision(real, f102, "0x0000").name == "A"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, f102, "0x2003")

    f101hd = real.find_chip("STM32F101ZE")
    assert list(f101hd.part_numbers) == ["STM32F101xC", "STM32F101xD", "STM32F101xE"]
    assert [r.name for r in f101hd.revisions] == ["Z", "1", "Y", "2", "3", "X"]
    assert resolve_revision(real, f101hd, "0x1001").name == "Z"


def test_lines_keep_their_own_groups(real):
    keys = {
        tuple(real.find_chip(p).part_numbers)
        for p in (
            "STM32F101C8",
            "STM32F102C8",
            "STM32F103C8",
            "STM32F101RC",
            "STM32F103RC",
        )
    }
    assert len(keys) == 5


def test_queries_on_new_lines(real):
    tools = make_core_tools(real)
    by_id = {r.id: r for r in real.records}
    early = tools["get_errata"](
        chip="STM32F102C8", peripheral="core", silicon_revision="A"
    )
    late = tools["get_errata"](
        chip="STM32F102C8", peripheral="core", silicon_revision="Y"
    )
    early_ids = {e["id"] for e in early["errata"]}
    assert "st-stm32f1-103md-newer-compiler-sequences-unsupported" in early_ids
    assert early_ids - {e["id"] for e in late["errata"]} == {
        "st-stm32f1-103md-newer-compiler-sequences-unsupported"
    }
    hd = tools["get_errata"](chip="STM32F101VE", silicon_revision="Z")
    assert hd["count"] == len(
        [r for r in _doc(real, "ES0340") if "Z" in r.affected_silicon_revisions]
    )
    assert all(by_id[e["id"]].source.document_id == "ES0340" for e in hd["errata"])
