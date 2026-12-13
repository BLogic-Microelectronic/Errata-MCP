"""A Tiva C matrix mark with a footnote ("X (1)") still marks its revision."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "importers" / "ti"))

import ti_table


def test_footnoted_x_marks_its_revision():
    lines = [
        "                 Table 2. Advisory to Silicon Revision Matrix",
        "                                                              1     2     3",
        "   HIB#16   Application Code May Miss New Tamper Event        X     X     X",
        "   HIB#17   WAKE Cannot be Used to Wake From Hibernate Mode   X (1)",
        "   HIB#18   Can get two Matches per day in Calendar Mode      X     X     X",
        "   ELEC#03  Some Title                                              X(1)",
        "5    Known Design Exceptions to Functional Specifications",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {
        "HIB#16": ["1", "2", "3"],
        "HIB#17": ["1"],
        "HIB#18": ["1", "2", "3"],
        "ELEC#03": ["2"],
    }


def test_a_footnote_alone_is_not_a_mark():
    lines = [
        "                 Table 2. Advisory to Silicon Revision Matrix",
        "                                                              1     2     3",
        "   ETH#04   SMI Electrical Section Update (1)                 X     X     X",
        "5    Known Design Exceptions to Functional Specifications",
    ]
    assert ti_table.matrix("\n".join(lines)).rows == {"ETH#04": ["1", "2", "3"]}
