"""Read the summary table of an ST errata sheet (Table 3, "Summary of device limitations").

Section 1 of every ST errata sheet repeats each limitation in one table row:
its section number, its title and one status cell per silicon revision column:

    A  limitation applicable, workaround available
    P  limitation applicable, partial workaround available
    N  limitation applicable, no workaround available
    -  limitation not applicable

The documentation errata are in a separate table (Table 4) and are not
limitations, so they are not read here. A cell may carry a footnote mark, as in
``N(1)`` or ``N (1)``; the mark is dropped.

Some sheets (ES0565 Rev 9) also print ``A/-``, ``P/-`` or ``N/-``: the
limitation applies to early parts of that revision and is fixed on later parts
of the same revision. Such a cell is kept as written; :func:`status_letter`
gives its workaround letter and :func:`partly_affected` its revisions.

The text is ``pdftotext -layout`` output. The table's revision columns are not
read from the column headers, whose layout differs between sheets; they are
listed in ``COLUMNS`` per document revision, as read from the sheet by a person.
A sheet revision missing from ``COLUMNS`` cannot be checked until a person adds
its columns.
"""

from __future__ import annotations

import re

# Workaround status of a record for each status letter of Table 3.
WORKAROUND_STATUS = {"A": "available", "P": "partial", "N": "none"}

# (document id, document revision) -> the revision column(s) of Table 3, left
# to right. A column that covers several revisions (ES0392 prints "Rev. T, V,
# 4, 5, 6" in one column) lists them all. Read from each sheet's Table 3
# header on 2026-12-13.
COLUMNS: dict[tuple[str, str], list[list[str]]] = {
    ("ES096", "15"): [["A"], ["B"], ["Z"], ["1"], ["Y"], ["2"], ["3"], ["X"]],
    ("ES0182", "19"): [["A"], ["Z"], ["1"], ["2"], ["Y"], ["4"], ["5"], ["6"]],
    ("ES0206", "24"): [["A"], ["Y"], ["1"], ["3"], ["4"], ["5"], ["B"]],
    ("ES0222", "9"): [["A"], ["1"], ["Z"]],
    ("ES0204", "11"): [["Z"], ["Y"], ["1"]],
    ("ES0334", "9"): [["A"], ["Z"], ["1"]],
    ("ES0231", "6"): [["Z"], ["Y"], ["1"]],
    ("ES0394", "18"): [["Y"], ["X"], ["A"], ["X"]],
    ("ES0292", "8"): [["A"], ["B"], ["1", "P", "Q", "Z"]],
    ("ES0322", "5"): [["A"], ["B"], ["Y", "1", "X"]],
    ("ES0332", "6"): [["A"], ["1", "Z"]],
    ("ES0251", "6"): [["A"], ["Z"], ["Y"], ["1", "P", "Q", "X"]],
    ("ES0125", "16"): [["A", "Y"], ["X"], ["W"], ["1", "V"]],
    ("ES0240", "6"): [["A"], ["Z"], ["Y"], ["1", "X"]],
    ("ES0241", "6"): [["A", "Z"], ["Y"], ["X", "W"], ["1", "V"]],
    ("ES0242", "7"): [["A"], ["1", "Z"]],
    ("ES0578", "1"): [["V"], ["V"], ["Y"]],
    ("ES0224", "10"): [["A", "Z"], ["1", "Y"]],
    ("ES0247", "8"): [["Z"]],
    ("ES0258", "8"): [["Z"]],
    ("ES0246", "8"): [["Z"]],
    ("ES0260", "9"): [["Z"]],
    ("ES0261", "5"): [["Y"]],
    ("ES0189", "6"): [["B"]],
    ("ES0230", "4"): [["B"]],
    ("ES0232", "6"): [["Z"], ["Y"], ["1"]],
    ("ES0237", "8"): [["Z"]],
    ("ES0284", "5"): [["Y"]],
    ("ES0297", "5"): [["Y"]],
    ("ES022", "11"): [["2"], ["Z"]],
    ("ES0136", "7"): [["A"]],
    ("ES0348", "10"): [["A"], ["1"]],
    ("ES0569", "4"): [["A"], ["Z"]],
    ("ES0624", "1"): [["A"]],
    ("ES0618", "1"): [["Z"]],
    ("ES0568", "4"): [["A"], ["Z"]],
    ("ES0602", "3"): [["A"]],
    ("ES0603", "2"): [["A"]],
    ("ES0661", "1"): [["Y"]],
    ("ES0677", "2"): [["Z"]],
    ("ES0620", "5"): [["Z"], ["B"], ["X"]],
    ("ES0656", "1"): [["A"], ["Z"]],
    ("ES0657", "1"): [["A"], ["Z"]],
    ("ES0644", "4"): [["Z"]],
    ("ES0659", "2"): [["A"]],
    ("ES0626", "3"): [["Z"], ["X"]],
    ("ES0448", "9"): [["A"], ["B"], ["Z"]],
    ("ES0500", "6"): [["Z"], ["Y"]],
    ("ES0506", "5"): [["Z"], ["Y"]],
    ("ES0557", "10"): [["B"], ["Z"]],
    ("ES0556", "7"): [["B"], ["Z"]],
    ("ES0592", "7"): [["A"], ["B"]],
    ("ES0637", "3"): [["B"]],
    ("ES0660", "4"): [["C"]],
    ("ES0612", "9"): [["Z"]],
    ("ES0673", "5"): [["A"]],
    ("ES0633", "3"): [["9"]],
    ("ES0632", "3"): [["9"]],
    ("ES0631", "3"): [["9"]],
    ("ES0584", "3"): [["Z"]],
    ("ES0250", "13"): [["3"], ["4"]],
    ("ES0287", "6"): [["A"], ["1"], ["2"]],
    ("ES0298", "8"): [["A"], ["1"]],
    ("ES0299", "6"): [["A"], ["1"], ["Z"]],
    ("ES0340", "17"): [["Z"], ["1"], ["Y"], ["2"], ["3"], ["X"]],
    ("ES0392", "16"): [["Y", "W"], ["X"], ["T", "V", "4", "5", "6"]],
    ("ES0412", "6"): [["B"], ["Y", "1", "2"], ["X", "3"]],
    ("ES0418", "6"): [["B"], ["Y", "1", "2"], ["X", "3"]],
    ("ES0468", "6"): [["B"], ["Y", "1", "2"], ["X", "3"]],
    ("ES0487", "7"): [["Z", "3"], ["Y", "4"], ["X", "5", "6"]],
    ("ES0488", "7"): [["Z", "3"], ["Y", "4"], ["X", "5", "6"]],
    ("ES0486", "7"): [["Z", "3"], ["Y", "4"], ["X", "5", "6"]],
    ("ES0544", "4"): [["A"], ["Z"], ["Y", "1"]],
    ("ES0545", "4"): [["A"], ["Z"], ["Y", "1"]],
    ("ES0499", "12"): [["X"], ["W"], ["U"]],
    ("ES0546", "4"): [["A"], ["Z"], ["Y", "1"]],
    ("ES0547", "4"): [["A"], ["Z", "3"], ["Y", "4"]],
    ("ES0549", "4"): [["A"], ["Z", "3"], ["Y", "4"]],
    ("ES0553", "6"): [["X"], ["W"]],
    ("ES0548", "4"): [["A"], ["Z", "3"], ["Y", "4"]],
    ("ES0561", "6"): [["A"], ["Z"], ["Y"]],
    ("ES0565", "9"): [["A"], ["Z"], ["X"], ["W", "4"]],
    ("ES0587", "6"): [["Z"], ["Y"]],
    ("ES0595", "4"): [["Z"]],
    ("ES0621", "3"): [["A"]],
    ("ES0639", "1"): [["A"], ["Z"]],
    ("ES0683", "1"): [["A"]],
    ("ES0430", "10"): [["Z"], ["Y"], ["X"]],
    ("ES0431", "10"): [["Z"], ["Y"], ["X"]],
    ("ES0523", "7"): [["A"], ["Z"]],
    ("ES0346", "7"): [["1"], ["A"]],
    ("ES0005", "12"): [["Y", "X", "1", "V", "2", "3", "4", "5"]],
    ("ES0445", "7"): [["T", "U", "V", "4", "5", "6"]],
    ("ES0219", "6"): [["A", "1", "2"], ["A", "1", "2"], ["B", "1", "2"], ["A", "1"]],
    ("ES0291", "4"): [["A", "1"], ["Y", "1", "2"]],
    ("ES0243", "4"): [["A", "1"]],
    ("ES0282", "4"): [["A"]],
    ("ES0236", "5"): [["A", "1", "2"]],
    ("ES0202", "6"): [["B", "1", "2"]],
    ("ES0318", "11"): [["A"], ["Z"]],
    ("ES0456", "6"): [["A"]],
    ("ES0387", "11"): [["Y"]],
    ("ES0335", "19"): [["B"]],
    ("ES0393", "10"): [["Y"], ["W"], ["V"]],
    ("ES0510", "4"): [["Z"]],
    ("ES0491", "9"): [["A"], ["Z"]],
    ("ES0478", "12"): [["Z"], ["X"]],
    ("ES0305", "15"): [["Z"], ["B"], ["1"], ["C"]],
    ("ES0372", "8"): [["A"], ["1"]],
    ("ES0596", "10"): [["Y"], ["B"]],
    ("ES0678", "1"): [["Z"]],
    ("ES0321", "14"): [["A"], ["1"]],
    ("ES0325", "7"): [["A"], ["1"], ["Z"]],
    ("ES0234", "5"): [["Z"], ["B"], ["Y", "1", "2"]],
    ("ES0223", "6"): [["Z"], ["B"], ["Y", "1"]],
    ("ES0265", "5"): [["A", "1"]],
    ("ES0264", "4"): [["A"]],
    ("ES0263", "4"): [["B", "1", "2"]],
    ("ES0262", "4"): [["Y", "1"]],
    ("ES0283", "4"): [["A"]],
    ("ES0438", "13"): [["B"], ["Z"], ["Y"]],
    ("ES0539", "6"): [["Z"], ["Y"]],
    ("ES0598", "6"): [["B"], ["Y"], ["X"]],
    ("ES0628", "1"): [["A"], ["Z"]],
    ("ES0290", "7"): [["Z", "1"]],
    ("ES0360", "5"): [["A", "1"]],
}

# Some older sheets (ES0219, ES0291) give Table 3 one column per part group
# instead of one per revision: "Rev. STM32F070xB Y, 1, 2". For those, this
# lists the part numbers of each column, left to right, and COLUMNS lists the
# revisions printed in each column. A record then names the part groups it
# covers, and is checked only against those columns.
PART_COLUMNS: dict[tuple[str, str], list[list[str]]] = {
    ("ES0219", "6"): [["STM32F030x4"], ["STM32F030x6"], ["STM32F030x8"], ["STM32F030xC"]],
    ("ES0291", "4"): [["STM32F070x6"], ["STM32F070xB"]],
    ("ES0332", "6"): [["STM32L011xx"], ["STM32L021xx"]],
    ("ES0578", "1"): [
        ["STM32L100C6", "STM32L100R8", "STM32L100RB"],
        ["STM32L100RC"],
        ["STM32L100C6-A", "STM32L100R8-A", "STM32L100RB-A"],
    ],
}

# Most sheets number these tables 3 and 4; sheets with no separate table of
# part numbers (ES0468, ES0547) number them 2 and 3.
_TABLE3 = re.compile(r"Table \d+\. Summary of device limitations")
_TABLE4 = re.compile(r"Table \d+\. Summary of device documentation errata")
# ES0290 and ES0360 head section 2 "Description of device limitations" and have
# no Table 4, so without the second form the body headings would overwrite the rows.
_SECTION2_RE = re.compile(r"^\s*2\s+Description of device (?:errata|limitations)\s*$")
# A row starts with an optional function name, then the section number "2.x.y".
# The function name may hold a hyphen ("Arm Cortex-M4" in ES0438, "Arm Cortex-M33"
# in ES0598 and ES0628), and a "®" ("Cortex®-M7" in ES0290 and ES0360).
_ROW_RE = re.compile(r"^\s*(?:[A-Za-z][A-Za-z0-9_/® -]*?\s{2,})?(2\.\d+\.\d+)\b(.*)$")
_CELL_RE = re.compile(r"^([ANP](?:/-)?|-)\s?(?:\(\d+\))?$")

_TABLE3_OLD = re.compile(r"Table \d+\. Summary of silicon limitations")
# Older sheets (ES0258 Rev 8) print Table 3 as "Summary of silicon
# limitations". A left column names each group ("Section 2.1: System
# limitations") in a merged cell, so its words can sit in front of any row of
# the group; rows read "2.1.2: <title>" (or "Section 2.1.2: <title>"), and a
# status cell can sit on a wrapped line of the title. No Table 4 follows: the
# body starts with the heading "2.1  <group title>".
# ES0005 Rev 12 also prints "D" (documentation erratum) as a row's cell, in
# the same table; such a row is not a limitation and is left out.
_OLD_ROW_RE = re.compile(r"^(?:\s*\S.{0,60}?\s+)?\s*(?:Section\s+)?(2\.\d+\.\d+)(?::|(?=\s{2,})|$)(.*)$")
_OLD_END_RE = re.compile(r"^\s*2\.1\s{2,}\S")


def _trailing_cells(text: str) -> list[str]:
    cells: list[str] = []
    for chunk in reversed(re.split(r"\s{2,}", text.strip())):
        c = _CELL_RE.match(chunk)
        if not c:
            break
        cells.append(c.group(1))
    return cells[::-1]


def _old_limitations(lines: list[str]) -> dict[str, list[str]]:
    """Rows of an older "Summary of silicon limitations" table.

    A row's cells are its trailing status tokens; when the row's own line has
    none, they are taken from the first following line (before the next row)
    that ends in status tokens, or from a line of status tokens alone just
    above it. The first reading of a section wins, so the body's headings do
    not overwrite the table. A row whose cell is "D" (documentation erratum)
    is left out.
    """
    rows: dict[str, list[str]] = {}
    documentation: set[str] = set()
    pending: str | None = None
    above: list[str] = []
    for line in lines:
        if rows and _OLD_END_RE.match(line):
            break
        m = _OLD_ROW_RE.match(line)
        if m:
            section = m.group(1)
            cells = _trailing_cells(m.group(2))
            pending = None
            if section in rows or section in documentation:
                above = []
                continue
            if not cells and above:
                cells = above
            above = []
            if cells == ["D"] or re.split(r"\s{2,}", m.group(2).strip())[-1] == "D":
                documentation.add(section)
                continue
            rows[section] = cells
            if not cells:
                pending = section
            continue
        if line.strip() == "D":
            if pending is not None:
                del rows[pending]
                documentation.add(pending)
                pending = None
            else:
                above = ["D"]
            continue
        cells = _trailing_cells(line)
        if not cells:
            continue
        if pending is not None:
            rows[pending] = cells
            pending = None
        elif all(_CELL_RE.match(c) for c in re.split(r"\s{2,}", line.strip())):
            above = cells
    return rows


def limitations(text: str) -> dict[str, list[str]]:
    """Section -> status cells (left to right) of every row of Table 3.

    Empty when the text has no Table 3. The table may run over several pages;
    it ends at Table 4 or at the heading of section 2. Older sheets whose table
    is captioned "Summary of silicon limitations" are read by
    :func:`_old_limitations`.
    """
    rows: dict[str, list[str]] = {}
    inside = False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not inside and not _TABLE3.search(line) and _TABLE3_OLD.search(line):
            return _old_limitations(lines[i + 1 :])
        if _TABLE3.search(line):
            inside = True
            continue
        if not inside:
            continue
        if _TABLE4.search(line) or _SECTION2_RE.match(line):
            break
        m = _ROW_RE.match(line)
        if not m:
            continue
        # Status cells are the trailing tokens, each set off by two or more
        # spaces; a one-letter last word of the title ("... in mode A") is
        # set off by one space and so is not read as a cell.
        cells: list[str] = []
        for chunk in reversed(re.split(r"\s{2,}", m.group(2).strip())):
            c = _CELL_RE.match(chunk)
            if not c:
                break
            cells.append(c.group(1))
        rows[m.group(1)] = cells[::-1]
    return rows


def status_letter(cell: str) -> str:
    """The workaround letter of a cell ("A/-" -> "A")."""
    return cell[0]


def partly_affected(cells: list[str], columns: list[list[str]]) -> list[str]:
    """The revisions whose cell is "A/-", "P/-" or "N/-", in column order."""
    return [rev for cell, col in zip(cells, columns, strict=True) if cell.endswith("/-") for rev in col]


def affected(cells: list[str], columns: list[list[str]]) -> list[str]:
    """The revisions whose cell is not "-", in column order."""
    return [rev for cell, col in zip(cells, columns, strict=True) if cell != "-" for rev in col]
