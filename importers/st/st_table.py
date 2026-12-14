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
    ("ES0290", "7"): [["Z", "1"]],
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
}

# Some older sheets (ES0219, ES0291) give Table 3 one column per part group
# instead of one per revision: "Rev. STM32F070xB Y, 1, 2". For those, this
# lists the part numbers of each column, left to right, and COLUMNS lists the
# revisions printed in each column. A record then names the part groups it
# covers, and is checked only against those columns.
PART_COLUMNS: dict[tuple[str, str], list[list[str]]] = {
    ("ES0219", "6"): [["STM32F030x4"], ["STM32F030x6"], ["STM32F030x8"], ["STM32F030xC"]],
    ("ES0291", "4"): [["STM32F070x6"], ["STM32F070xB"]],
}

# Most sheets number these tables 3 and 4; sheets with no separate table of
# part numbers (ES0468, ES0547) number them 2 and 3.
_TABLE3 = re.compile(r"Table \d+\. Summary of device limitations")
_TABLE4 = re.compile(r"Table \d+\. Summary of device documentation errata")
_SECTION2_RE = re.compile(r"^\s*2\s+Description of device errata\s*$")
# A row starts with an optional function name, then the section number "2.x.y".
_ROW_RE = re.compile(r"^\s*(?:[A-Za-z][A-Za-z0-9_/ ]*?\s{2,})?(2\.\d+\.\d+)\b(.*)$")
_CELL_RE = re.compile(r"^([ANP](?:/-)?|-)\s?(?:\(\d+\))?$")
# A line that holds nothing but one status cell, far to the right.
_LONE_CELL_RE = re.compile(r"^\s{20,}([ANP](?:/-)?|-)\s?(?:\(\d+\))?\s*$")
# A status cell at the end of a line, set off by at least one space.
_TAIL_CELL_RE = re.compile(r"\s([ANP](?:/-)?|-)\s?(?:\(\d+\))?\s*$")


def limitations(text: str) -> dict[str, list[str]]:
    """Section -> status cells (left to right) of every row of Table 3.

    Empty when the text has no Table 3. The table may run over several pages;
    it ends at Table 4 or at the heading of section 2.
    """
    rows: dict[str, list[str]] = {}
    lone: list[str] = []
    tails: dict[str, list[str]] = {}
    current: str | None = None
    inside = False
    for line in text.splitlines():
        if _TABLE3.search(line):
            inside = True
            continue
        if not inside:
            continue
        if _TABLE4.search(line) or _SECTION2_RE.match(line):
            break
        cell = _LONE_CELL_RE.match(line)
        if cell:
            lone.append(cell.group(1))
            continue
        m = _ROW_RE.match(line)
        if not m:
            tail = _TAIL_CELL_RE.search(line)
            if current is not None and tail:
                tails[current].append(tail.group(1))
            continue
        current = m.group(1)
        tail = _TAIL_CELL_RE.search(m.group(2))
        tails[current] = [tail.group(1)] if tail else []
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
    # Sheets with a single status column (ES0290 Rev 7) can print each row's
    # cell on a line of its own, above or below the row's section number. When
    # no row line carries a cell and there is exactly one such lone cell per
    # row, they are the rows' cells in table order.
    if rows and not any(rows.values()) and len(lone) == len(rows):
        rows = {section: [c] for section, c in zip(rows, lone, strict=True)}
    # Or the cell follows the title after a single space, on the row's line or
    # on a wrapped line of the same row. Taken only when every row has exactly
    # one such cell.
    elif rows and not any(rows.values()) and all(len(tails[s]) == 1 for s in rows):
        rows = {section: list(tails[section]) for section in rows}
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
