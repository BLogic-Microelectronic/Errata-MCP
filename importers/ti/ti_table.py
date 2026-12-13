"""Read the advisory tables of a TI errata document (MSPM0, MSP430, TM4C).

Before the advisory descriptions, a TI errata document lists every advisory in
a table per category (functional, preprogrammed software, debug only, fixed by
compiler). Each row names an advisory and puts a check mark under each silicon
revision the advisory is present in:

                        Errata Number         Rev C        Rev D
    ADC_ERR_01                                  ✓            ✓
    ADC_ERR_04                                  ✓

The text is ``pdftotext -layout`` output, so a check mark is placed in a
column by its horizontal position. Column headings are read from the lines
around "Errata Number", because some span two lines ("Rev B," over "C, D", or
"Rev A (Prototype X-" over "Marked Products)"). A heading may name several
revisions ("Rev A, B"); a mark under it covers all of them.

With a single revision column, every check mark of a row is under it, however
far the extracted text shifted it. An advisory listed in two category tables
keeps the first table's marks; a disagreement is kept as a note.

A row with no check mark lists an advisory that is present in none of the
document's revisions (the document's notes then say it does not affect the
device).

Tiva C (TM4C) documents have one "Advisory to Silicon Revision Matrix"
instead, continued over pages, with numbered revisions under "Affected" and an
X under each affected one:

    Advisory Number   Advisory Title                         Affected
                                                              6        7
    ADC#01            Retriggering a Sample Sequencer ...     X        X
    MEM#03            EEPROM Data May be Corrupted ...        X
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

CHECK = "✓"

# MSPM0 ids name the module and number ("ADC_ERR_01", "CRC/CRCP_ERR_01");
# MSP430 ids run them together ("BCL12", "USCI40", "CPU4").
_ID_RE = re.compile(
    rf"^\s*([A-Z][A-Z0-9_/]*_ERR_\d+\b|[A-Z][A-Z0-9]*?[A-Z]\d+(?=[\s{CHECK}]*$))"
)
_START_RE = re.compile(r"^\d+\s+Functional Advisories\s*$")
# MSP430 documents put the nomenclature section (package marking names such as
# "RHB32") between the tables and the advisory descriptions.
_END_RE = re.compile(
    r"^\d+\s+(?:Advisory Descriptions|Nomenclature, Package Symbolization\b.*)\s*$"
)
# How far above "Errata Number" a heading set on its own lines may start
# (MSP430 tables print "Rev C", "Rev B", "Rev A" staggered over blank lines).
_HEADING_LOOKBACK = 12
_CHUNK_RE = re.compile(r"\S+(?: \S+)*")
_REV_TOKEN_RE = re.compile(r"^[A-Z0-9]{1,2}$")


# Tiva C matrix: "Table 2. Advisory to Silicon Revision Matrix (continued)",
# rows "ADC#01  Title ...  X  X", ending at "5 Known Design Exceptions ...".
_TM4C_TABLE_RE = re.compile(r"^Table \d+\. Advisory to Silicon Revision Matrix\b")
_TM4C_ID_RE = re.compile(r"^\s*([A-Z][A-Z0-9]*#\d+)\s")
_TM4C_END_RE = re.compile(r"^\d+\s+Known Design Exceptions\b")
_TM4C_REVS_RE = re.compile(r"^\s*\d+(?:\s+\d+)*\s*$")
_TM4C_MARK = "X"


@dataclass
class Column:
    center: float
    start: int
    end: int
    text: str

    @property
    def revisions(self) -> list[str]:
        label = re.sub(
            r"\([^)]*\)?", " ", self.text
        )  # "(Prototype X- Marked Products)"
        label = re.sub(r"^\s*Rev\.?", "", label)
        return [t for t in re.split(r"[,\s]+", label) if _REV_TOKEN_RE.match(t)]


@dataclass
class Matrix:
    rows: dict[str, list[str]] = field(default_factory=dict)  # advisory -> revisions
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _chunks(line: str) -> list[tuple[int, int, str]]:
    """Runs of text separated by two or more spaces: (start, end, text)."""
    return [(m.start(), m.end(), m.group(0)) for m in _CHUNK_RE.finditer(line)]


def _columns(lines: list[str], i: int) -> list[Column]:
    """The revision columns of the table whose "Errata Number" heading is line i."""
    near = [
        j
        for j in range(max(0, i - 2), min(len(lines), i + 3))
        if CHECK not in lines[j] and not _ID_RE.match(lines[j])
    ]
    cols: list[Column] = []
    for j in near:  # every chunk that starts with "Rev" opens a column
        for start, end, text in _chunks(lines[j]):
            if text.startswith("Rev"):
                cols.append(Column((start + end) / 2, start, end, text))
    for j in near:  # other chunks under or over a column continue its heading
        for start, end, text in _chunks(lines[j]):
            if text.startswith("Rev") or "Errata Number" in text:
                continue
            for c in cols:
                if start < c.end and end > c.start and text not in c.text:
                    c.text = f"{c.text} {text}" if j > i else f"{text} {c.text}"
                    break
    for c in _staggered_columns(lines, i):
        if not any(c.start < o.end and c.end > o.start for o in cols):
            cols.append(c)
    # "Rev B," above "C, D": the line above was read first; keep reading order.
    cols.sort(key=lambda c: c.center)
    return cols


def _staggered_columns(lines: list[str], i: int) -> list[Column]:
    """Headings on lines of their own above "Errata Number", blank lines between.

    Only lines whose every chunk starts with "Rev" count; the first other
    non-blank line ends the heading. Columns the lines next to the heading
    already gave are kept.
    """
    cols: list[Column] = []
    for j in range(i - 1, max(-1, i - 1 - _HEADING_LOOKBACK), -1):
        chunks = _chunks(lines[j])
        if not chunks:
            continue
        if not all(text.startswith("Rev") for _, _, text in chunks):
            break
        cols.extend(Column((a + b) / 2, a, b, text) for a, b, text in chunks)
    return cols


def tm4c_matrix(text: str) -> Matrix:
    """Advisory -> revisions for a Tiva C "Advisory to Silicon Revision Matrix"."""
    out = Matrix()
    lines = text.splitlines()
    inside = False
    cols: list[Column] = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if _TM4C_TABLE_RE.match(stripped):
            inside = True
            cols = []  # each page repeats the heading
            continue
        if not inside:
            continue
        if _TM4C_END_RE.match(stripped):
            break
        if not cols and _TM4C_REVS_RE.match(line):
            cols = [Column((a + b) / 2, a, b, t) for a, b, t in _chunks(line)]
            continue
        m = _TM4C_ID_RE.match(line)
        if not m:
            continue
        advisory = m.group(1)
        if not cols:
            out.problems.append(f"{advisory}: a row before any revision heading")
            continue
        revs: list[str] = []
        for start, end, chunk in _chunks(line[m.end(1) :]):
            if chunk != _TM4C_MARK:
                continue
            pos = m.end(1) + (start + end) / 2
            col = min(cols, key=lambda c: abs(c.center - pos))
            if abs(col.center - pos) > 6:
                out.problems.append(
                    f"{advisory}: a mark at column {int(pos)} is under no heading"
                )
                continue
            if col.text not in revs:
                revs.append(col.text)
        if advisory in out.rows:
            out.problems.append(f"{advisory}: listed twice in the matrix")
            continue
        out.rows[advisory] = revs
    return out


def matrix(text: str) -> Matrix:
    """Advisory -> the revisions its row marks, for every advisory table."""
    if any(_TM4C_TABLE_RE.match(line.strip()) for line in text.splitlines()):
        return tm4c_matrix(text)
    out = Matrix()
    lines = text.splitlines()
    inside = False
    cols: list[Column] = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if _START_RE.match(stripped):
            inside = True
            continue
        if not inside:
            continue
        if _END_RE.match(stripped):
            break
        if "Errata Number" in line:
            cols = _columns(lines, i)
            if not cols:
                out.problems.append(
                    f"no revision columns read for the table at line {i + 1}"
                )
            continue
        m = _ID_RE.match(line)
        if not m:
            continue
        advisory = m.group(1)
        revs: list[str] = []
        for pos, ch in enumerate(line):
            if ch != CHECK:
                continue
            if not cols:
                out.problems.append(
                    f"{advisory}: a check mark before any column heading"
                )
                continue
            col = min(cols, key=lambda c: abs(c.center - pos))
            if len(cols) > 1 and not col.start - 6 <= pos <= col.end + 6:
                out.problems.append(
                    f"{advisory}: a check mark at column {pos} is under no heading"
                )
                continue
            revs.extend(r for r in col.revisions if r not in revs)
        if advisory in out.rows:
            # Listed in a second category table: the first (functional) row is
            # kept, and a disagreement is noted for a person.
            if sorted(out.rows[advisory]) != sorted(revs):
                out.notes.append(
                    f"{advisory}: a later table marks {', '.join(revs) or 'no revision'}; "
                    f"the first marks {', '.join(out.rows[advisory]) or 'no revision'}"
                )
            continue
        out.rows[advisory] = revs
    return out
