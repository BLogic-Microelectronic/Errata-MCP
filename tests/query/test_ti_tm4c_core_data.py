"""Checks on the Cortex-M4F core errata from SPMZ637 (Arm's notice) under TM4C."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
sys.path.insert(0, str(ROOT / "importers" / "ti"))

import ti_freshness
import ti_table

FILES = {
    "tm4c123": DATA_DIR / "ti" / "tm4c123" / "errata-spmz637.yaml",
    "tm4c129": DATA_DIR / "ti" / "tm4c129" / "errata-spmz637.yaml",
}
REVISIONS = {"tm4c123": ["6", "7"], "tm4c129": ["1", "2", "3"]}

# A shortened SPMZ637 text with the lines the readers use: the contents lines
# with dot leaders, the erratum headings and their status lines.
NOTICE_LINES = [
    "Cortex-M4 (AT520) and Cortex-M4F (AT521)",
    "Date of Issue: 14-Jan-2011      ARM Errata Notice   Document Revision 3.0",
    "   752770: Interrupted loads to SP can cause erroneous behaviour .......... 9",
    "   740454: BRCHSTAT may be non-optimal in some cases ....................... 12",
    "ERRATA - CATEGORY 2",
    "752770: Interrupted loads to SP can cause erroneous behaviour",
    "Status",
    "Affects:          product Cortex-M4.",
    "Fault status:     Cat 2, Present in: r0p0,r0p1, Open.",
    "ERRATA - SYSTEM",
    "740454: BRCHSTAT may be non-optimal in some cases",
    "Affects:          product Cortex-M4.",
    "Fault status:     System, Present in: r0p0, Fixed in r0p1.",
]
NOTICE = "\n".join(NOTICE_LINES)

pytestmark = pytest.mark.skipif(
    not all(f.is_file() for f in FILES.values()), reason="SPMZ637 data absent"
)


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_spmz637_records(real):
    recs = [r for r in real.records if r.source.document_id == "SPMZ637"]
    assert len(recs) == 4
    for family, revs in REVISIONS.items():
        mine = {r.vendor_ref: r for r in recs if r.family == family}
        assert set(mine) == {"Arm 752770", "Arm 740454"}
        for ref, rec in mine.items():
            number = ref.split()[1]
            assert rec.id == f"ti-{family}-core-arm{number}"
            assert rec.peripheral == "core"
            assert list(rec.affected_silicon_revisions) == revs
            assert rec.fixed_in_revision is None
            assert list(rec.unverified_fields) == ["affected_silicon_revisions"]
            src = rec.source
            assert (src.document_revision, src.date, src.section) == (
                "3.0",
                "2011-01-14",
                number,
            )
            assert src.url == "https://www.ti.com/lit/pdf/SPMZ637"
        assert mine["Arm 752770"].workaround.status == "available"
        assert mine["Arm 740454"].workaround.status == "none"
        assert mine["Arm 740454"].impact == "performance"


def test_core_errata_reach_both_tm4c_lines(real):
    tools = make_query_tools(real)
    for chip in ("TM4C123GH6PM", "TM4C1294NCPDT"):
        got = tools["check_before_coding"](chip=chip, peripheral="core")
        assert {"Arm 752770", "Arm 740454"} <= {e["vendor_ref"] for e in got["errata"]}


def test_arm_notice_rows():
    assert ti_table.is_arm_notice(NOTICE)
    table = ti_table.matrix(NOTICE)
    assert table.problems == []
    assert table.rows == {"Arm 752770": ["r0p0", "r0p1"], "Arm 740454": ["r0p0"]}


def test_a_ti_sheet_is_not_an_arm_notice():
    # TM4C sheets name SPMZ637 and "Errata Notice" but have no fault status lines.
    text = (
        "see the ARM Core Cortex-M4 (AT520) and Cortex-M4F (AT521) Errata Notice\n"
        "Table 2. Advisory to Silicon Revision Matrix\n"
    )
    assert not ti_table.is_arm_notice(text)


def test_a_status_without_revisions_is_a_problem():
    text = NOTICE.replace("Present in: r0p0, Fixed", "Fixed")
    table = ti_table.matrix(text)
    assert "Arm 740454" not in table.rows
    assert table.problems


def test_freshness_reads_the_arm_revision():
    cited = ti_freshness.Cited(
        "SPMZ637",
        frozenset({"3.0"}),
        frozenset({"https://www.ti.com/lit/pdf/SPMZ637"}),
        frozenset({"Arm 752770", "Arm 740454"}),
    )
    assert ti_freshness.compare(cited, NOTICE) == []
    newer = NOTICE.replace("Document Revision 3.0", "Document Revision 4.0")
    assert ti_freshness.compare(cited, newer) == [
        "data cites revision 3.0; the document is now SPMZ637 revision 4.0"
    ]
