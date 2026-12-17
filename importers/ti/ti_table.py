"""Read the advisory tables of a TI errata document (MSPM0, MSP430, TM4C, C2000, CC13xx/CC26xx, AM13).

Before the advisory descriptions, a TI errata document lists every advisory in
a table per category (functional, preprogrammed software, debug only, fixed by
compiler). Each row names an advisory and puts a check mark under each silicon
revision the advisory is present in:

                        Errata Number         Rev C        Rev D
    ADC_ERR_01                                  ✓            ✓
    ADC_ERR_04                                  ✓

The text is ``pdftotext -layout`` output, so a check mark is placed in a
column by its horizontal position. Column headings are read from the lines
around "Errata Number", because some span two or three lines ("Rev B," over
"C, D", "Rev A (Prototype X-" over "Marked Products)", or "Rev B" over
"(Prototype X-" over "Marked Products)"); the pieces are joined top to bottom.
A heading may name several revisions ("Rev A, B"); a mark under it covers all
of them.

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
Hercules (RM4x, TMS570) documents cover one silicon revision each, named on
the cover ("Silicon Revision C"), and have no matrix. Their table "Known
Design Exceptions to Functional Specifications" lists every advisory with its
title and page; each listed advisory affects the cover's revision:

    ADC#1 — Injecting current into an input channel shared between ... 9
    CORTEX-R4#26 (ARM ID-577077) — Thumb STREXD Treated As NOP ...      13

TI also lists ARM's own errata notice for the Cortex-M4F core (SPMZ637) on
its TM4C product pages. That notice has no TI matrix; each erratum heading
("752770: Interrupted loads to SP ...") is followed by a status line that
names the core revisions it is present in:

    752770: Interrupted loads to SP can cause erroneous behaviour
    Fault status: Cat 2, Present in: r0p0,r0p1, Open.

Its rows are keyed "Arm 752770" (the vendor_ref form used for Arm core
errata) and give core revisions (r0p0, r0p1), not the silicon revisions of
any TI device.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CHECK = "✓"

# MSPM0 ids name the module and number ("ADC_ERR_01", "CRC/CRCP_ERR_01");
# MSP430 ids run them together ("BCL12", "USCI40", "CPU4").
_ID_RE = re.compile(
    rf"^\s*([A-Z][A-Z0-9_/]*_ERR_\d+\b|[A-Z][A-Z0-9]*?[A-Z]\d+(?=[\s{CHECK}]*$))"
)
# Older MSP430 "Device Erratasheet" documents (SLAZ628S, SLAZ633S, 2019) call
# the tables "1 Functional Errata Revision History" ... "4 Fixed by Compiler
# Errata Revision History" and follow them with "5 Package Markings".
_START_RE = re.compile(r"^\d+\s+Functional (?:Advisories|Errata Revision History)\s*$")
# MSP430 documents put the nomenclature section (package marking names such as
# "RHB32") between the tables and the advisory descriptions.
_END_RE = re.compile(
    r"^\d+\s+(?:Advisory Descriptions|Nomenclature, Package Symbolization\b.*|Package Markings)\s*$"
)
# How far above "Errata Number" a heading set on its own lines may start
# (MSP430 tables print "Rev C", "Rev B", "Rev A" staggered over blank lines).
_HEADING_LOOKBACK = 24
_CHUNK_RE = re.compile(r"\S+(?: \S+)*")
_REV_TOKEN_RE = re.compile(r"^[A-Z0-9]{1,2}$")


# Tiva C matrix: "Table 2. Advisory to Silicon Revision Matrix (continued)",
# rows "ADC#01  Title ...  X  X", ending at "5 Known Design Exceptions ...".
_TM4C_TABLE_RE = re.compile(r"^Table \d+\. Advisory to Silicon Revision Matrix\b")
_TM4C_ID_RE = re.compile(r"^\s*([A-Z][A-Z0-9]*#\d+)\s")
_TM4C_END_RE = re.compile(r"^\d+\s+Known Design Exceptions\b")
_TM4C_REVS_RE = re.compile(r"^\s*\d+(?:\s+\d+)*\s*$")
# A mark may carry a footnote ("X (1)" on SPMZ850 HIB#17: date codes before
# 0x38); the X still marks the revision.
_TM4C_MARK_RE = re.compile(r"^X(?:\s*\(\d+\))?$")


@dataclass
class Column:
    center: float
    start: int
    end: int
    text: str
    line: int = -1  # the line its "Rev" chunk is on; heading lines above it go first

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
                cols.append(Column((start + end) / 2, start, end, text, j))
    for j in near:  # other chunks under or over a column continue its heading
        for start, end, text in _chunks(lines[j]):
            if text.startswith("Rev") or "Errata Number" in text:
                continue
            for c in cols:
                if start < c.end and end > c.start and text not in c.text:
                    # Below the "Rev" line it follows; above it, it comes first.
                    # "Rev B" over "(Prototype X-" over "Marked Products)" on
                    # the "Errata Number" line (SLVSJM6A) reads in that order.
                    c.text = f"{c.text} {text}" if j > c.line else f"{text} {c.text}"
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
        cols.extend(Column((a + b) / 2, a, b, text, j) for a, b, text in chunks)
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
            if not _TM4C_MARK_RE.match(chunk):
                continue
            pos = m.end(1) + start + 0.5  # the X itself, not its footnote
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


# CC13xx/CC26xx sheets may print the heading without a table number, or with
# a plain one ("Table 1. Advisories Matrix", CC2640R2F).
_YES_TABLE_RE = re.compile(
    r"^(?:Table \d+(?:-\d+)?\. )?Advisories Matrix(?: \(continued\))?$"
)
# A column can name several revisions that share the marks ("E/F", "F, G").
_YES_REV = r"[A-Z0-9]{1,2}(?:(?:/|, )[A-Z0-9]{1,2})*"
_YES_REV_SPLIT_RE = re.compile(r"/|, ")
_YES_REVS_RE = re.compile(rf"^\s*(?:{_YES_REV}\s+)*{_YES_REV}\s*$")
# CC13xx/CC26xx rows start "Advisory Radio_01 \u2014 <title>"; the id is the key.
# CC2640R2F numbers them instead ("Advisory 01 \u2014", once "Advisory 03\u2014");
# the key is then "Advisory 01", as the sheet's own headings read.
_YES_ID_RE = re.compile(r"^Advisory ([A-Za-z0-9]+(?:_[A-Za-z0-9]+)+) \u2014 ")
_YES_NUM_RE = re.compile(r"^(Advisory \d+) ?\u2014 ")
_YES_FOOTER = ("Submit Document Feedback", "Copyright \u00a9")
_YES = "Yes"
_YES_WORDS = (_YES, "YES")  # AM13E230x prints the marks in capitals, with "NO" for none
_NO_WORDS = ("\u2013", "-", "NO")
# AM13E230x rows give the advisory id ("ADC_ERR_01") in the module column.
_YES_ERR_ID_RE = re.compile(r"^[A-Z0-9]+_ERR_\d+$")
# Page header and footer lines carry the document number ("SPRZ412N – MAY").
_YES_DOC_LINE_RE = re.compile(r"\b[A-Z]{4}\d{3}[A-Z]* \u2013 ")


def advisory_key(title: str) -> str:
    """The form a "Yes" matrix title is compared in: one space between words."""
    return " ".join(title.split())


def yes_matrix(text: str) -> Matrix:
    """Advisory title -> revisions for a C2000 "Advisories Matrix".

    C2000 errata name an advisory only by its title (no number). Each row
    gives a module, the title (wrapped over lines) and "Yes" (or a dash) under
    every silicon revision:

        MODULE        DESCRIPTION                        0     A     B     C
        ADC           ADC: ADC Post-Processing Block      Yes   Yes   Yes   Yes
                      Limit Compare
                      Analog Trim of Some TMX Devices     Yes   Yes    -     -

    The title column starts at the same place on every row of a page; it is
    taken as the column most rows' title starts at, because a long module name
    can run into it ("Analog Subsystem Analog Subsystem: ..."). The key is the
    title as one line (see ``advisory_key``); a title broken after a hyphen is
    joined without a space.

    CC13xx/CC26xx (SimpleLink) errata use the same layout, sometimes with the
    heading "Advisories Matrix" and no table number. Their rows read
    "Advisory Radio_01 \u2014 <title>", so the key is the advisory id instead.
    A column heading can name revisions that share the marks ("E/F"); a "Yes"
    under it covers each of them.

    AM13E230x errata print "YES" and "NO" and give the advisory id
    ("ADC_ERR_01") in the module column; such rows are keyed by that id, and a
    title wrapped onto the line above the id is ignored.
    """
    out = Matrix()
    pages: list[tuple[list[Column], list[tuple[int, str]]]] = []
    inside = False
    for i, line in enumerate(text.splitlines()):
        stripped = line.strip()
        if _YES_TABLE_RE.match(stripped):
            inside = True
            pages.append(([], []))  # each page repeats the heading
            continue
        if not inside:
            continue
        if any(f in line for f in _YES_FOOTER) or _YES_DOC_LINE_RE.search(line):
            inside = False
            continue
        cols, rows = pages[-1]
        if not cols:
            if _YES_REVS_RE.match(line):
                cols.extend(Column((a + b) / 2, a, b, t) for a, b, t in _chunks(line))
            continue
        rows.append((i, line))

    for cols, rows in pages:
        if not cols:
            if rows:
                out.problems.append(
                    "an Advisories Matrix page with no revision columns"
                )
            continue
        left = min(c.start for c in cols) - 4

        def marks(line: str) -> list[tuple[float, str]]:
            found = []
            for start, _end, chunk in _chunks(line):
                if start < left:
                    continue
                pos = start
                for word in chunk.split(" "):
                    if word in _YES_WORDS or word in _NO_WORDS:
                        found.append((pos + len(word) / 2, word))
                    pos += len(word) + 1
            return found

        starts: Counter[int] = Counter()
        for _i, line in rows:
            m = marks(line)
            if not m:
                continue
            first = min(p for p, _w in m) - 2
            before = [c for c in _chunks(line) if c[1] <= first]
            if before:
                starts[before[-1][0]] += 1
        if not starts:
            continue
        desc_col = starts.most_common(1)[0][0]

        title: list[str] = []
        revs: list[str] = []
        row_id: list[str] = []

        def cut(line: str, end: int | None = None) -> str:
            # A line shifted left by the extraction can put the title's first
            # word across desc_col; start at that word instead.
            at = desc_col
            while 0 < at < len(line) and line[at - 1] != " " and line[at] != " ":
                at -= 1
            return line[at:end].strip()

        def flush() -> None:
            if not title:
                return
            key = ""
            for part in title:
                key += part if not key or key.endswith("-") else " " + part
            key = advisory_key(key)
            m = _YES_ID_RE.match(key) or _YES_NUM_RE.match(key)
            if m:
                key = m.group(1)
            if row_id:
                key = row_id.pop()
            if key in out.rows:
                out.problems.append(f"{key}: listed twice in the matrix")
            else:
                out.rows[key] = list(revs)
            title.clear()

        for i, line in rows:
            if not line.strip():
                flush()
                continue
            m = marks(line)
            if m:
                flush()
                revs = []
                first = int(min(p for p, _w in m)) - 2
                part = cut(line, first)
                ident = line[: min(desc_col, first)].strip()
                if _YES_ERR_ID_RE.match(ident):
                    row_id.append(ident)
                    part = part or ident  # the title is on the lines around it
                if not part:
                    out.problems.append(f"line {i + 1}: marks with no title")
                    continue
                title.append(part)
                for pos, word in m:
                    if word not in _YES_WORDS:
                        continue
                    col = min(cols, key=lambda c: abs(c.center - pos))
                    if abs(col.center - pos) > 8:
                        out.problems.append(
                            f"line {i + 1}: a mark at column {int(pos)} is under no heading"
                        )
                    else:
                        revs.extend(
                            r
                            for r in _YES_REV_SPLIT_RE.split(col.text)
                            if r not in revs
                        )
            elif title:
                part = cut(line)
                if part:
                    title.append(part)
        flush()
    return out


TITLES_DIR = Path(__file__).resolve().parent / "titles"


def record_titles(document_id: str) -> dict[str, str]:
    """Record id -> advisory title, for documents whose advisories have no ids.

    C2000 errata name an advisory only by its title, which is too long for a
    vendor_ref, so ``titles/<DOCUMENT_ID>.yaml`` maps each record to its row in
    the "Yes" matrix. Documents without such a file give an empty map.
    """
    path = TITLES_DIR / f"{document_id}.yaml"
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(k): advisory_key(str(v)) for k, v in data.items()}


def advisory_of(record, titles: dict[str, str]) -> str:
    """The table row a record is checked against: its title or its vendor_ref."""
    return titles.get(record.id) or record.vendor_ref or ""


_SINGLE_COVER_RE = re.compile(r"^Silicon Revision ([A-Z0-9]+)$")
_SINGLE_TABLE_RE = re.compile(
    r"^Table \d+\. Known Design Exceptions to Functional Specifications$"
)
_SINGLE_ROW_RE = re.compile(
    r"^\s*([A-Z][A-Z0-9_\-]*#[A-Z]?\d+)(?:\s*\([^)]*\))?\s+\u2014\s"
)


def single_revision(text: str) -> str | None:
    """The revision a Hercules sheet's cover names, or None for other documents."""
    head = [line.strip() for line in text.splitlines()[:12] if line.strip()]
    for line in head:
        m = _SINGLE_COVER_RE.match(line)
        if m:
            return m.group(1)
    return None


def single_revision_matrix(text: str, revision: str) -> Matrix:
    """Hercules sheets: every advisory in the exceptions table affects ``revision``.

    The table runs over pages ("(continued)" headings repeat it) and ends where
    the first advisory description starts, at its "Severity" line.
    """
    out = Matrix()
    inside = False
    for line in text.splitlines():
        stripped = line.strip()
        if _SINGLE_TABLE_RE.match(stripped):
            inside = True
            continue
        if not inside:
            continue
        if stripped.startswith("Severity"):
            break
        m = _SINGLE_ROW_RE.match(line)
        if m and m.group(1) not in out.rows:
            out.rows[m.group(1)] = [revision]
    if not out.rows:
        out.problems.append(
            f"no rows read from the exceptions table of the revision {revision} sheet"
        )
    return out


# Arm errata notices (SPMZ637): "752770: Interrupted loads to SP ..." headings,
# each followed by "Fault status: Cat 2, Present in: r0p0,r0p1, Open."
_ARM_NOTICE_RE = re.compile(r"\bErrata Notice\b")
_ARM_HEADING_RE = re.compile(r"^\s*(\d{6}):\s+\S")
_ARM_STATUS_RE = re.compile(r"\bFault status:")
_ARM_PRESENT_RE = re.compile(r"Present in:\s*(r\d+p\d+(?:\s*,\s*r\d+p\d+)*)")


def is_arm_notice(text: str) -> bool:
    """True for an Arm errata notice (it has "Fault status:" lines, no TI tables)."""
    return bool(_ARM_NOTICE_RE.search(text)) and bool(_ARM_STATUS_RE.search(text))


def arm_notice_matrix(text: str) -> Matrix:
    """Rows keyed "Arm <id>": the core revisions its "Present in:" status names."""
    out = Matrix()
    lines = text.splitlines()
    current: str | None = None
    for i, line in enumerate(lines):
        m = _ARM_HEADING_RE.match(line)
        if m:
            current = m.group(1)  # the table of contents lists them too
        if not _ARM_STATUS_RE.search(line):
            continue
        # The status may wrap onto the next line.
        status = line + " " + (lines[i + 1] if i + 1 < len(lines) else "")
        present = _ARM_PRESENT_RE.search(status)
        if current is None or present is None:
            out.problems.append(
                f"line {i + 1}: a fault status with no erratum or revisions"
            )
            continue
        key = f"Arm {current}"
        if key in out.rows:
            out.problems.append(f"{key}: two fault status lines")
            continue
        out.rows[key] = [r.strip() for r in present.group(1).split(",")]
        current = None
    return out


def matrix(text: str) -> Matrix:
    """Advisory -> the revisions its row marks, for every advisory table."""
    if is_arm_notice(text):
        return arm_notice_matrix(text)
    if any(_TM4C_TABLE_RE.match(line.strip()) for line in text.splitlines()):
        return tm4c_matrix(text)
    if any(_YES_TABLE_RE.match(line.strip()) for line in text.splitlines()):
        return yes_matrix(text)
    single = single_revision(text)
    if single and any(
        _SINGLE_TABLE_RE.match(line.strip()) for line in text.splitlines()
    ):
        return single_revision_matrix(text, single)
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
