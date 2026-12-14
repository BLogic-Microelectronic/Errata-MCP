"""Hercules sheets (one silicon revision each) give their rows to the cross-check."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "importers" / "ti"))

import ti_table

COVER = ["RM48x Microcontroller", "Silicon Revision C", "Silicon Errata", ""]
TABLE = [
    "          The following table lists the known exceptions to the functional specifications.",
    "                   Table 1. Known Design Exceptions to Functional Specifications",
    "Title    ...........................................................................   Page",
    "    ADC#1 — Injecting current into an input channel shared between the two ADCs causes a DC offset",
    "           results of other channels ................................................ 9",
    "    CORTEX-R4#26 (ARM ID-577077) — Thumb STREXD Treated As NOP If Same Register .... 13",
    "    DEVICE#B053 — CPU code execution could be halted on a device warm reset ....... 28",
    "    FMC#67 (FLASH WRAPPER#67) — Error Status Register Bit B2_COR_ERR Set ........... 40",
    "    ETM_R4#16 — ETM-R4 Fails To Trace VNT Packet .................................. 39",
    "                 Table 1. Known Design Exceptions to Functional Specifications (continued)",
    " VIM#27 — Unexpected phantom interrupt ............................................ 62",
    "ADC#1                     Injecting current into an input channel shared between",
    "Severity                  3 - Medium",
    "DEVICE#999 — mentioned later in a description, not a row",
]


def test_rows_of_a_single_revision_sheet():
    table = ti_table.matrix("\n".join(COVER + TABLE))
    assert table.problems == []
    assert table.rows == {
        "ADC#1": ["C"],
        "CORTEX-R4#26": ["C"],
        "DEVICE#B053": ["C"],
        "FMC#67": ["C"],
        "ETM_R4#16": ["C"],
        "VIM#27": ["C"],
    }


def test_the_cover_names_the_revision():
    cover = ["TMS570LS12x/11x Microcontroller", "Silicon Revision B", "Silicon Errata"]
    assert ti_table.matrix("\n".join(cover + TABLE)).rows["VIM#27"] == ["B"]


def test_without_a_cover_revision_the_reader_is_not_used():
    # Other TI documents name "Known Design Exceptions" too; only a sheet whose
    # cover names one silicon revision is read this way.
    assert ti_table.single_revision("\n".join(TABLE)) is None
    assert ti_table.matrix("\n".join(TABLE)).rows == {}


def test_an_empty_table_is_a_problem():
    text = "\n".join(COVER + TABLE[:3] + ["Severity   3 - Medium"])
    table = ti_table.matrix(text)
    assert table.rows == {}
    assert table.problems
