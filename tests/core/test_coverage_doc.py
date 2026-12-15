"""docs/COVERAGE.md must match the shipped data (ROADMAP section 2).

The README describes the data without counts and links to that page, so the
numbers live in one place that CI keeps current. One row per manufacturer:
chip groups, records and source documents. One row per chip group (revision
map): the chips column names the group's part numbers, the records column its
errata count, and every document revision and date the group's records cite
appears in the revision column.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
COVERAGE = ROOT / "docs" / "COVERAGE.md"

# Manufacturer column of the "By manufacturer" table -> vendor directory.
MANUFACTURERS = {
    "STMicroelectronics (STM32)": "st",
    "Texas Instruments": "ti",
    "NXP": "nxp",
    "Nordic Semiconductor": "nordic",
    "Espressif (ESP32)": "espressif",
    "Raspberry Pi": "raspberrypi",
}

pytestmark = pytest.mark.skipif(
    not any(DATA_DIR.glob("*/*/*.yaml")), reason="shipped data not present"
)


def coverage_rows() -> list[list[str]]:
    text = COVERAGE.read_text(encoding="utf-8")
    section = text.split("## Chip groups", 1)[1]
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


def manufacturer_rows() -> dict[str, list[str]]:
    text = COVERAGE.read_text(encoding="utf-8")
    section = text.split("## By manufacturer", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        if line.startswith("|") and not line.startswith(("| ---", "| Manufacturer")):
            cells = [c.strip().strip("*") for c in line.strip("|").split("|")]
            rows[cells[0]] = cells
    return rows


def test_manufacturer_counts_match(dataset):
    rows = manufacturer_rows()
    assert set(rows) == set(MANUFACTURERS) | {"Total"}
    assert set(MANUFACTURERS.values()) == {r.vendor for r in dataset.records}
    for name, vendor in MANUFACTURERS.items():
        recs = [r for r in dataset.records if r.vendor == vendor]
        docs = {r.source.document_id for r in recs}
        cells = rows[name]
        assert cells[2] == f"{len(dataset.chips(vendor)):,}", name
        assert cells[3] == f"{len(recs):,}", name
        assert cells[4] == f"{len(docs):,}", name
    total = rows["Total"]
    assert total[2] == f"{len(list(dataset.chips())):,}"
    assert total[3] == f"{len(dataset.records):,}"
    assert total[4] == f"{len({r.source.document_id for r in dataset.records}):,}"


def test_readme_has_no_counts_to_go_stale():
    """Counts belong in docs/COVERAGE.md, which this file checks."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/COVERAGE.md" in text
    assert not re.search(r"\b\d[\d,]* (records|chip groups)\b", text)
    assert not re.search(r"badge/errata_records-\d", text)
