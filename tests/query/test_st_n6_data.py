"""Checks on the STM32N6xxxx data from ST ES0620 Rev 5 (data/st/stm32n6)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0620_FILE = DATA_DIR / "st" / "stm32n6" / "errata-es0620.yaml"

pytestmark = pytest.mark.skipif(not ES0620_FILE.is_file(), reason="ES0620 data absent")

PARTS = ["STM32N645xx", "STM32N647xx", "STM32N655xx", "STM32N657xx"]
COUNTS = {
    "2.1": 3, "2.2": 22, "2.3": 2, "2.4": 11, "2.5": 1, "2.6": 8, "2.7": 1, "2.8": 1, "2.9": 4,
    "2.10": 1, "2.11": 2, "2.12": 2, "2.13": 1, "2.14": 3, "2.15": 1, "2.16": 2, "2.17": 6,
}  # fmt: skip


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _recs(real):
    return [r for r in real.records if r.source.document_id == "ES0620"]


def test_es0620_is_complete(real):
    recs = _recs(real)
    got: dict[str, int] = {}
    for r in recs:
        group = r.source.section.rsplit(".", 1)[0]
        got[group] = got.get(group, 0) + 1
    assert got == COUNTS
    assert len({r.source.section for r in recs}) == 71
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("5", "2026-08-07")
    }
    for r in recs:
        assert r.id.startswith("st-stm32n6-")
        assert r.family == "stm32n6"
        assert list(r.part_numbers) == PARTS
        assert not r.unverified_fields


def test_revision_columns(real):
    by_sec = {r.source.section: r for r in _recs(real)}
    # Z only, fixed in B.
    assert list(by_sec["2.2.8"].affected_silicon_revisions) == ["Z"]
    assert by_sec["2.2.8"].fixed_in_revision == "B"
    # Z and B, fixed in X.
    assert list(by_sec["2.2.18"].affected_silicon_revisions) == ["Z", "B"]
    assert by_sec["2.2.18"].fixed_in_revision == "X"
    # All three revisions.
    assert list(by_sec["2.4.2"].affected_silicon_revisions) == ["Z", "B", "X"]
    assert by_sec["2.4.2"].fixed_in_revision is None


def test_chip_and_revision(real):
    chip = real.find_chip("STM32N657xx")
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ["Z", "B", "X"]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32N645xx", silicon_revision="X")["errata"]
    ids = {e["id"] for e in out}
    assert "st-stm32n6-eth-est-gcl-switch-short-ctr" in ids
    assert "st-stm32n6-usb-download-na-payload-no-checksum" not in ids
