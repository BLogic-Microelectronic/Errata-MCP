"""The README "Data coverage" tables must match the shipped data (ROADMAP section 2).

One row per chip group (revision map): the chips column names the group's
part numbers, the records column its errata count, and every document revision
and date the group's records cite appears in the revision column.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"

pytestmark = pytest.mark.skipif(
    not any(DATA_DIR.glob("*/*/*.yaml")), reason="shipped data not present"
)


def coverage_rows() -> list[list[str]]:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    section = text.split("## Data coverage", 1)[1]
    rows = []
    for line in section.splitlines()[1:]:
        if line.startswith("## "):
            break
        if line.startswith("|") and not line.startswith("| ---"):
            rows.append([c.strip() for c in line.strip("|").split("|")])
    assert rows and rows[0][0] == "Chips", "coverage table not found"
    # One table per manufacturer, each with its own header row.
    return [r for r in rows if r[0] != "Chips"]


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def test_one_row_per_chip_group(dataset):
    rows = {r[0] for r in coverage_rows()}
    groups = {", ".join(c.part_numbers) for c in dataset.chips()}
    assert rows == groups


def test_record_counts_match(dataset):
    counts = {r[0]: int(r[3]) for r in coverage_rows()}
    for chip in dataset.chips():
        assert counts[", ".join(chip.part_numbers)] == chip.errata_count, chip.key


def test_cited_revisions_and_dates_are_listed(dataset):
    revisions = {r[0]: r[2] for r in coverage_rows()}
    for chip in dataset.chips():
        cell = revisions[", ".join(chip.part_numbers)]
        for record in dataset.records_for_chip(chip):
            src = record.source
            # An undated sheet (schema 0.4) is listed as "undated".
            assert (src.date or "undated") in cell, (record.id, src.date, cell)
            assert re.search(
                rf"(?<![\w.]){re.escape(src.document_revision)}(?![\w.])", cell
            ), (
                record.id,
                src.document_revision,
                cell,
            )


def test_at_a_glance_totals_and_badge_match(dataset):
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    total = len(dataset.records)
    groups = len(list(dataset.chips()))
    glance = text.split("## At a glance", 1)[1].split("\n## ", 1)[0]
    total_row = next(
        line for line in glance.splitlines() if line.startswith("| **Total**")
    )
    cells = [c.strip().strip("*") for c in total_row.strip("|").split("|")]
    assert cells[2] == str(groups)
    assert cells[3] == f"{total:,}"
    assert f"badge/errata_records-{total}-" in text
