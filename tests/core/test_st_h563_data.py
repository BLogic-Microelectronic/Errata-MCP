"""Checks on the STM32H562xx/STM32H563xx/STM32H573xx data from ST ES0565 (data/st/stm32h5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0565_FILE = DATA_DIR / "st" / "stm32h5" / "errata-es0565.yaml"

pytestmark = pytest.mark.skipif(not ES0565_FILE.is_file(), reason="ES0565 data absent")

PREFIX = "st-stm32h5-563-"


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def by_section(real):
    return {r.source.section: r for r in real.records if r.source.document_id == "ES0565"}


def test_es0565_is_complete(real, by_section):
    recs = [r for r in real.records if r.source.document_id == "ES0565"]
    assert len(recs) == 110  # rows of ES0565 Rev 9, Table 3
    assert len(by_section) == len(recs)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in by_section)
    # Documentation errata are not limitations and have no record.
    assert not {"2.2.24", "2.4.3", "2.9.1"} & set(by_section)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("9", "2026-11-02")
    }
    assert all(r.id.startswith(PREFIX) for r in recs)


def test_fixed_within_a_revision(by_section):
    r = by_section["2.2.19"]  # Table 3: A, A/-, -, -
    assert list(r.affected_silicon_revisions) == ["A", "Z"]
    assert list(r.partially_affected_revisions) == ["Z"]
    assert r.fixed_in_revision == "X"
    assert "SFSP" in r.partially_affected_note
    r = by_section["2.2.22"]  # N, N, N/-, -
    assert list(r.partially_affected_revisions) == ["X"]
    assert r.fixed_in_revision == "W"
    for section in ("2.2.35", "2.2.36", "2.2.37", "2.2.38", "2.2.39", "2.2.40"):
        assert list(by_section[section].partially_affected_revisions) == ["X"], section
        assert by_section[section].fixed_in_revision == "W", section
    partial = {s for s, r in by_section.items() if r.partially_affected_revisions}
    assert partial == {"2.2.19", "2.2.22"} | {f"2.2.{n}" for n in range(35, 41)}


def test_last_column_covers_w_and_4(by_section):
    r = by_section["2.16.1"]  # -, A, A, A
    assert list(r.affected_silicon_revisions) == ["Z", "X", "W", "4"]
    assert r.fixed_in_revision is None
    assert list(by_section["2.8.1"].affected_silicon_revisions) == ["A"]
    assert by_section["2.8.1"].fixed_in_revision == "Z"


def test_rev_ids(real):
    chip = real.find_chip("STM32H563ZI")
    assert [(r.name, r.id_value) for r in chip.revisions] == [
        ("A", "0x1000"),
        ("Z", "0x1001"),
        ("X", "0x1007"),
        ("W", "0x100F"),
        ("4", "0x100F"),
    ]


def test_query_by_rev_id(real):
    get_errata = make_core_tools(real)["get_errata"]
    by_id = get_errata(chip="STM32H573IIK3Q", silicon_revision="0x1000", peripheral="clock")
    by_name = get_errata(chip="STM32H573IIK3Q", silicon_revision="A", peripheral="clock")
    ids = {e["id"] for e in by_id["errata"]}
    assert ids == {e["id"] for e in by_name["errata"]}
    assert PREFIX + "hse-oscillator-not-working" in ids
    rev_z = get_errata(chip="STM32H573IIK3Q", silicon_revision="Z", peripheral="clock")
    assert PREFIX + "hse-oscillator-not-working" not in {e["id"] for e in rev_z["errata"]}
