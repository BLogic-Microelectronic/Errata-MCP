#!/usr/bin/env python3
"""Import Espressif silicon errata from a checkout of espressif/esp-chip-errata.

The importer turns the vendor's reStructuredText sources into mcu-errata-mcp YAML
(schema v0.1). It splits the work in two:

* Facts are read from the source on every run: the vendor's errata number, the
  revisions each chip lists as affected (from the description's ``tags`` block,
  checked against the summary table), whether a fixed revision exists, and the
  document's version and date (``.lbcf.yml``, checked against the revision
  history).
* Prose is never generated from vendor text. Titles, summaries, trigger
  conditions, workarounds and the detectability class come from the
  hand-written files in ``editorial/<target>.yaml``. Each entry records the
  SHA-256 of the source file it was written against (``reviewed_source``); when
  the source changes, the entry is reported as STALE until someone re-reads the
  source, updates the entry and stamps it again.

Usage (from the repository root)::

    python importers/espressif/esp_errata_import.py --source PATH            # report only
    python importers/espressif/esp_errata_import.py --source PATH --write    # update data/
    python importers/espressif/esp_errata_import.py --source PATH --stamp esp32/gpio-edge-interrupts

``PATH`` is a git checkout of https://github.com/espressif/esp-chip-errata.
The report lists new, changed and removed records compared with the YAML
already under ``data/espressif/``, plus sources without an editorial entry and
editorial entries whose source changed. Exit status: 0 when the output is (or
would be) complete and current, 1 when something needs a human, 2 on usage or
parse errors.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote

import yaml
from mcu_errata_mcp.core import Impact, canonical_peripheral

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EDITORIAL_DIR = HERE / "editorial"
DEFAULT_DATA_DIR = REPO_ROOT / "data"

VENDOR = "espressif"
SCHEMA_VERSION = "0.2"

# Targets: ESP-IDF target name -> (family slug, chip series name in .lbcf.yml).
TARGETS: dict[str, tuple[str, str]] = {
    "esp32": ("esp32", "ESP32"),
    "esp32s3": ("esp32s3", "ESP32-S3"),
    "esp32c3": ("esp32c3", "ESP32-C3"),
    "esp32s2": ("esp32s2", "ESP32-S2"),
    "esp32c6": ("esp32c6", "ESP32-C6"),
    "esp32h2": ("esp32h2", "ESP32-H2"),
    "esp32p4": ("esp32p4", "ESP32-P4"),
    "esp32c5": ("esp32c5", "ESP32-C5"),
    "esp32c61": ("esp32c61", "ESP32-C61"),
    "esp32s31": ("esp32s31", "ESP32-S31"),
    "esp32c2": ("esp32c2", "ESP8684"),
}

# Editorial fields copied into a record, in output order.
EDITORIAL_RECORD_FIELDS = (
    "title",
    "description_summary",
    "trigger_conditions",
    "workaround",
    "detectability",
)
DETECTABILITY = {"static", "revision_check", "documentation_only"}
IMPACT = frozenset(i.value for i in Impact)  # core enum (schema v0.2 + P10)
GITHUB_BLOB = (
    "https://github.com/espressif/esp-chip-errata/blob/{commit}/docs/en/{path}"
)
WORKAROUND_STATUS = {"available", "partial", "none"}

REV_RE = re.compile(r"^v[0-9]+\.[0-9]+$")


class ImportErrorReport(Exception):
    """A source file could not be parsed or contradicts itself."""


# --------------------------------------------------------------------------- #
# Source documents
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class DocumentInfo:
    target: str
    family: str
    series: str
    title: str
    version: str
    date: str
    link: str  # https://docs.espressif.com/projects/esp-chip-errata/en/latest/<target>/index.html
    doc_id: int
    # soc_series_base_filter in .lbcf.yml: the product name the vendor files the
    # document under ("ESP32-C2" for the ESP8684 document); usually the series.
    product: str = ""

    @property
    def part_numbers(self) -> list[str]:
        """Product name first, then the series name when it differs (ESP32-C2, ESP8684)."""
        names = [self.product or self.series, self.series]
        return list(dict.fromkeys(names))

    @property
    def base_url(self) -> str:
        return self.link.rsplit("/", 1)[0]

    @property
    def document_id(self) -> str:
        # The Sphinx project slug the PDF is named after, plus the target.
        return f"esp-chip-errata-{self.target}"

    def source(
        self, url: str, section: str, archive_url: str | None = None
    ) -> dict[str, Any]:
        out = {
            "document_id": self.document_id,
            "document_revision": self.version,
            "date": self.date,
            "url": url,
            "section": section,
            "title": self.title,
        }
        if archive_url:
            out["archive_url"] = archive_url
        return out


@dataclass
class SummaryRow:
    key: str  # e.g. 'esp32/gpio-edge-interrupts' or 'shared/sar-adc-adc2-not-work'
    category: str
    vendor_ref: str | None
    affected: list[str]
    partial: list[str]  # revisions marked 'Y*' (only some batches affected)


@dataclass
class Erratum:
    key: str
    path: Path
    sha256: str
    vendor_ref: str
    heading: str
    affected: list[str]
    solution: str
    fixed_in: str | None
    fix_kind: str  # 'fixed' | 'no_fix' | 'pending' | 'software' | 'partial_batches' | 'unknown'
    category: str = ""
    partial: list[str] = field(default_factory=list)


def read_documents(source: Path) -> dict[str, DocumentInfo]:
    """Document title, version, date and link per phase-1 target, from .lbcf.yml."""
    lbcf = yaml.safe_load((source / ".lbcf.yml").read_text(encoding="utf-8"))
    out: dict[str, DocumentInfo] = {}
    for target, (family, series) in TARGETS.items():
        entries = [
            e
            for e in lbcf.get("documents", [])
            if e.get("chip_series") == series and e.get("language") == "en"
        ]
        if len(entries) != 1:
            raise ImportErrorReport(
                f".lbcf.yml: expected one English document for {series}, found {len(entries)}"
            )
        e = entries[0]
        doc = DocumentInfo(
            target=target,
            family=family,
            series=series,
            title=str(e["document_name"]),
            version=str(e["version"]),
            date=str(e["revision_date"]),
            link=str(e["document_link"]),
            doc_id=int(e["doc_id"]),
            product=str(e.get("soc_series_base_filter") or "").strip(),
        )
        if not doc.link.startswith("https://") or not doc.link.endswith(
            f"/{target}/index.html"
        ):
            raise ImportErrorReport(
                f".lbcf.yml: unexpected document_link for {series}: {doc.link}"
            )
        _check_revision_history(source, doc)
        out[target] = doc
    return out


def _check_revision_history(source: Path, doc: DocumentInfo) -> None:
    """The newest entry in the revision history must match .lbcf.yml."""
    path = (
        source
        / "docs"
        / "en"
        / "revision-history"
        / f"{doc.target}-revision-history.rst"
    )
    text = path.read_text(encoding="utf-8")
    m = re.search(
        r"^\s*\* - (\d{4}-\d{2}-\d{2})\s*\n\s*- (v[0-9.]+)\s*$", text, re.MULTILINE
    )
    if not m:
        raise ImportErrorReport(f"{path}: cannot find the newest revision entry")
    if (m.group(1), m.group(2)) != (doc.date, doc.version):
        raise ImportErrorReport(
            f"{doc.series}: .lbcf.yml says {doc.version} ({doc.date}) but the revision history "
            f"starts with {m.group(2)} ({m.group(1)})"
        )


def errata_files(source: Path, target: str) -> list[str]:
    """Description file keys for a target, from the <TARGET>_DOCS list in conf_common.py."""
    conf = source / "docs" / "conf_common.py"
    tree = ast.parse(conf.read_text(encoding="utf-8"))
    var = f"{target.upper()}_DOCS"
    patterns: list[str] | None = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == var for t in node.targets
        ):
            patterns = ast.literal_eval(node.value)
    if patterns is None:
        raise ImportErrorReport(f"{conf}: no {var} list")
    desc_root = source / "docs" / "en" / "03-errata-description"
    keys: set[str] = set()
    for pat in patterns:
        if not pat.startswith("03-errata-description/"):
            continue
        rel = pat[len("03-errata-description/") :]
        matches = [
            p
            for p in desc_root.rglob("*.rst")
            if fnmatch.fnmatch(p.relative_to(desc_root).as_posix(), rel)
        ]
        # A wildcard may match nothing: ESP32-C61 has only shared descriptions,
        # so 03-errata-description/esp32c61/*.rst is empty. A plain file name
        # that matches nothing is still an error.
        if not matches and not any(c in rel for c in "*?["):
            raise ImportErrorReport(f"{conf}: {pat} matches no file")
        keys.update(
            p.relative_to(desc_root).with_suffix("").as_posix() for p in matches
        )
    return sorted(keys)


def chip_series(source: Path) -> list[str]:
    """Every chip series name with an errata document in the source.

    Two places name them: ``idf_target_to_chip_series`` in docs/conf_common.py
    (the series a document covers, e.g. "ESP8684" for target esp32c2) and the
    ``soc_series_base_filter`` of each document in .lbcf.yml (the product name
    the vendor files it under, e.g. "ESP32-C2" for the "ESP32-C2 (ESP8684)
    Series SoC Errata"). Both are used, so ESP32-C2 is excluded from the ESP32
    map although its series is called ESP8684.
    """
    conf = source / "docs" / "conf_common.py"
    names: set[str] | None = None
    for node in ast.parse(conf.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "idf_target_to_chip_series"
            for t in node.targets
        ):
            names = set(ast.literal_eval(node.value).values())
    if names is None:
        raise ImportErrorReport(f"{conf}: no idf_target_to_chip_series")
    lbcf = yaml.safe_load((source / ".lbcf.yml").read_text(encoding="utf-8"))
    for e in lbcf.get("documents", []):
        base = e.get("soc_series_base_filter")
        if isinstance(base, str) and base.strip():
            names.add(base.strip())
    return sorted(names)


def excluded_prefixes(series: str, all_series: list[str]) -> list[str]:
    """Other series whose names start with ``series`` (ESP32 -> ESP32-S2, ...), minimal set."""
    longer = sorted(
        s for s in all_series if s != series and s.upper().startswith(series.upper())
    )
    return [
        s
        for s in longer
        if not any(o != s and s.upper().startswith(o.upper()) for o in longer)
    ]


# --------------------------------------------------------------------------- #
# reStructuredText helpers
# --------------------------------------------------------------------------- #


def eval_only(expr: str, target: str) -> bool:
    """Evaluate a Sphinx ``.. only::`` expression (target names with and/or/not)."""
    tokens = expr.replace("(", " ( ").replace(")", " ) ").split()
    py = []
    for tok in tokens:
        if tok in ("and", "or", "not", "(", ")"):
            py.append(tok)
        elif re.fullmatch(r"[a-z0-9_]+", tok):
            py.append("True" if tok == target else "False")
        else:
            raise ImportErrorReport(f"unsupported token {tok!r} in '.. only:: {expr}'")
    return bool(eval(" ".join(py), {"__builtins__": {}}, {}))


def select_for_target(text: str, target: str) -> str:
    """Drop ``.. only::`` blocks that do not apply to ``target`` and unindent the ones that do."""
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^(\s*)\.\. only:: (.+?)\s*$", line)
        if not m:
            out.append(line)
            i += 1
            continue
        indent = len(m.group(1))
        keep = eval_only(m.group(2), target)
        j = i + 1
        block: list[str] = []
        while j < len(lines) and (not lines[j].strip() or _indent(lines[j]) > indent):
            block.append(lines[j])
            j += 1
        if keep:
            inner = [b for b in block if b.strip()]
            shift = min((_indent(b) for b in inner), default=indent) - indent
            out.extend(b[shift:] if b.strip() else "" for b in block)
        i = j
    return "\n".join(out)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def split_sections(text: str) -> dict[str, str]:
    """Map section title -> body for headings underlined with '^'."""
    lines = text.splitlines()
    sections: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if line.strip() and re.fullmatch(r"\^{3,}", nxt.strip()):
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            current, buf = line.strip(), []
            continue
        if re.fullmatch(r"\^{3,}", line.strip()):
            continue
        if current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip()
    return sections


def tags_for_target(text: str, target: str) -> list[str]:
    """Affected revisions listed in the ``.. only:: <target>`` / ``.. tags::`` block."""
    m = re.search(
        rf"^\.\. only:: {re.escape(target)}\s*\n\s*\n?\s+\.\. tags::\s*\n\s*\n?\s+([^\n]+)",
        text,
        re.MULTILINE,
    )
    if not m:
        return []
    revs = [r.strip() for r in m.group(1).split(",")]
    for r in revs:
        if not REV_RE.match(r):
            raise ImportErrorReport(
                f"unexpected revision name {r!r} in tags for {target}"
            )
    return revs


# --------------------------------------------------------------------------- #
# Parsing errata and tables
# --------------------------------------------------------------------------- #

_HEADING_RE = re.compile(r"^\[([A-Z0-9][A-Z0-9_.]*-[0-9][0-9.]*)\]\s+(.+?)\s*$")
# The fix sentence comes first; a note may follow it (e.g. CPU-3.3), and the
# sentence may say how it was fixed ("... `v1.0` by pulling pin 24 up", ESP32-S2
# SYSTEM-117). ESP32-C5 SRAM-436 says "Fixed in hardware starting from chip revision".
# ESP32-C2 XTAL-5948 goes on after a comma ("`v1.1`, which supports ...").
_FIXED_RE = re.compile(
    r"^Fixed in (?:hardware starting from )?chip revision :bdg-success:`(v[0-9]+\.[0-9]+)`(\.(\s|$)|,\s|\s+by\s)"
)
_PARTIAL_RE = re.compile(
    r"fixed in some batches of chip revision :bdg-success:`(v[0-9]+\.[0-9]+)`"
)
_NO_FIX = ":bdg-warning:`No fix` scheduled."
# The fix is promised for a revision that does not exist yet (ESP32-S31 RNG-891):
# no released revision fixes it, so fixed_in_revision is null and certain.
_PENDING = "To be fixed in the :bdg-warning:`next chip revision`."


def parse_erratum(source: Path, key: str, target: str) -> Erratum:
    path = source / "docs" / "en" / "03-errata-description" / f"{key}.rst"
    raw = path.read_text(encoding="utf-8")
    first = raw.splitlines()[0]
    m = _HEADING_RE.match(first)
    if not m:
        raise ImportErrorReport(f"{path}: first line is not '[REF] Title': {first!r}")
    affected = tags_for_target(raw, target)
    if not affected:
        raise ImportErrorReport(f"{path}: no tags block for {target}")
    text = select_for_target(raw, target)
    sections = split_sections(text)
    if "Description" not in sections:
        raise ImportErrorReport(f"{path}: missing Description section")
    # A few informational errata have no Solution section; they classify as 'unknown'.
    solution = " ".join(sections.get("Solution", "").split())
    fixed_in, kind = classify_solution(solution)
    return Erratum(
        key=key,
        path=path,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        vendor_ref=m.group(1),
        heading=m.group(2),
        affected=affected,
        solution=solution,
        fixed_in=fixed_in,
        fix_kind=kind,
    )


def classify_solution(solution: str) -> tuple[str | None, str]:
    """(fixed_in_revision, kind) from the text of the Solution section."""
    if solution == _NO_FIX:
        return None, "no_fix"
    if solution == _PENDING:
        return None, "pending"
    m = _FIXED_RE.match(solution)
    if m:
        return m.group(1), "fixed"
    if _PARTIAL_RE.search(solution):
        return None, "partial_batches"
    if "chip revision" not in solution and re.search(
        r"worked around .*ESP-IDF", solution
    ):
        return None, "software"
    return None, "unknown"


def parse_flat_tables(text: str) -> list[list[list[str]]]:
    """Every ``.. flat-table::`` in ``text`` as a list of rows of cell strings."""
    tables: list[list[list[str]]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if not lines[i].lstrip().startswith(".. flat-table::"):
            i += 1
            continue
        base = _indent(lines[i])
        i += 1
        rows: list[list[str]] = []
        while i < len(lines) and (not lines[i].strip() or _indent(lines[i]) > base):
            s = lines[i].strip()
            if s.startswith("* - "):
                rows.append([s[4:].strip()])
            elif s == "* -":
                rows.append([""])
            elif s.startswith("- ") and rows:
                rows[-1].append(s[2:].strip())
            elif s == "-" and rows:
                rows[-1].append("")
            i += 1
        tables.append(rows)
    return tables


_SPAN_RE = re.compile(r":[rc]span:`\d+`\s*")
_DOC_RE = re.compile(r":doc:`(?:/|\.\./)03-errata-description/([^`]+)`")


def parse_summary(source: Path, target: str) -> tuple[list[str], dict[str, SummaryRow]]:
    """Revision columns and one row per erratum from the errata summary table(s)."""
    path = source / "docs" / "en" / "02-errata-summary" / f"{target}-errata-summary.rst"
    text = select_for_target(path.read_text(encoding="utf-8"), target)
    columns: list[str] | None = None
    rows: dict[str, SummaryRow] = {}
    for table in parse_flat_tables(text):
        header0 = [_SPAN_RE.sub("", c) for c in table[0]]
        revs = [c.strip() for c in table[1]]
        if not all(REV_RE.match(r) for r in revs):
            raise ImportErrorReport(
                f"{path}: second header row is not a revision list: {revs}"
            )
        if columns is None:
            columns = revs
        elif columns != revs:
            raise ImportErrorReport(f"{path}: tables disagree on revision columns")
        has_errno = any("Errata No" in c for c in header0)
        category = ""
        for cells in table[2:]:
            idx = next((k for k, c in enumerate(cells) if _DOC_RE.search(c)), None)
            if idx is None:
                raise ImportErrorReport(f"{path}: row without :doc: link: {cells}")
            pre = [_SPAN_RE.sub("", c).strip() for c in cells[:idx]]
            full = 2 if has_errno else 1
            if len(pre) == full:
                category = pre[0]
            elif len(pre) != full - 1:
                raise ImportErrorReport(f"{path}: unexpected row shape: {cells}")
            errno = pre[-1] if has_errno else None
            marks = [c.strip() for c in cells[idx + 1 :]]
            if len(marks) != len(revs):
                raise ImportErrorReport(
                    f"{path}: row has {len(marks)} revision cells, expected {len(revs)}: {cells}"
                )
            key = _DOC_RE.search(cells[idx]).group(1)  # type: ignore[union-attr]
            rows[key] = SummaryRow(
                key=key,
                category=category,
                vendor_ref=errno,
                affected=[r for r, mk in zip(revs, marks, strict=True) if mk in ("Y", "Y*")],
                partial=[r for r, mk in zip(revs, marks, strict=True) if mk == "Y*"],
            )
    if columns is None:
        raise ImportErrorReport(f"{path}: no summary table")
    return columns, rows


def parse_revision_identification(
    source: Path, target: str
) -> tuple[list[str], list[str]]:
    """(revision names, eFuse/register fields) from the eFuse identification table."""
    path = (
        source
        / "docs"
        / "en"
        / "01-chip-identification"
        / target
        / "efuse-field-identification.rst"
    )
    text = path.read_text(encoding="utf-8")
    fields = [
        ln.strip()[2:].replace("\\_", "_")
        for ln in text.splitlines()
        if ln.startswith("- ")
    ]
    tables = parse_flat_tables(text)
    if not tables:
        raise ImportErrorReport(f"{path}: no flat-table")
    revs = [c.strip() for c in tables[0][1]]
    if not revs or not all(REV_RE.match(r) for r in revs):
        raise ImportErrorReport(f"{path}: cannot read revision names: {revs}")
    return revs, fields


# --------------------------------------------------------------------------- #
# Editorial
# --------------------------------------------------------------------------- #


def load_editorial(target: str) -> dict[str, dict[str, Any]]:
    path = EDITORIAL_DIR / f"{target}.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ImportErrorReport(
            f"{path}: top level must be a mapping of source key -> entry"
        )
    for key, entry in data.items():
        problems = check_editorial_entry(entry)
        if problems:
            raise ImportErrorReport(f"{path}: {key}: " + "; ".join(problems))
    return data


def check_editorial_entry(e: Any) -> list[str]:
    if not isinstance(e, dict):
        return ["entry must be a mapping"]
    out = []
    for f in ("slug", "peripheral", "reviewed_source", *EDITORIAL_RECORD_FIELDS):
        if f not in e:
            out.append(f"missing {f}")
    if e.get("detectability") not in DETECTABILITY:
        out.append(f"detectability must be one of {sorted(DETECTABILITY)}")
    w = e.get("workaround") or {}
    if w.get("status") not in WORKAROUND_STATUS:
        out.append(f"workaround.status must be one of {sorted(WORKAROUND_STATUS)}")
    if w.get("status") in ("available", "partial") and not w.get("summary"):
        out.append("workaround.summary is required unless status is none")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(e.get("slug", ""))):
        out.append("slug must be lower-case words joined by '-'")
    peripheral = str(e.get("peripheral", ""))
    canonical = canonical_peripheral(peripheral)
    if canonical is None:
        out.append(f"peripheral {peripheral!r} is not in schema/peripherals.yaml")
    elif canonical != peripheral:
        out.append(f"peripheral {peripheral!r} is a synonym; use {canonical!r}")
    if "impact" in e and e["impact"] not in IMPACT:
        out.append(f"impact must be one of {sorted(IMPACT)}")
    for h in w.get("handled_by", []) or []:
        if not isinstance(h, dict) or not re.fullmatch(
            r"[a-z0-9][a-z0-9._-]*", str(h.get("component", ""))
        ):
            out.append("workaround.handled_by entries need a lower-case component")
    return out


def stamp(target: str, key: str, sha256: str) -> None:
    """Set ``reviewed_source`` of one editorial entry, keeping the file's formatting."""
    path = EDITORIAL_DIR / f"{target}.yaml"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    start = next(
        (i for i, ln in enumerate(lines) if ln.rstrip("\n") == f"{key}:"), None
    )
    if start is None:
        raise ImportErrorReport(f"{path}: no entry {key!r}")
    for i in range(start + 1, len(lines)):
        if lines[i].strip() and not lines[i].startswith(" "):
            break
        m = re.match(r"^(\s+reviewed_source:).*$", lines[i])
        if m:
            lines[i] = f"{m.group(1)} {sha256}\n"
            path.write_text("".join(lines), encoding="utf-8")
            return
    raise ImportErrorReport(f"{path}: entry {key!r} has no reviewed_source line")


# --------------------------------------------------------------------------- #
# Building output
# --------------------------------------------------------------------------- #


@dataclass
class TargetResult:
    target: str
    family: str
    errata_doc: dict[str, Any] | None
    revision_doc: dict[str, Any]
    missing_editorial: list[Erratum] = field(default_factory=list)
    stale: list[tuple[Erratum, str]] = field(default_factory=list)
    orphans: list[str] = field(default_factory=list)
    errata: list[Erratum] = field(default_factory=list)
    problems: list[str] = field(
        default_factory=list
    )  # need a person, e.g. a missing note


def record_id(family: str, peripheral: str, slug: str) -> str:
    return f"{VENDOR}-{family}-{peripheral.replace('_', '')}-{slug}"


def build_target(
    source: Path, doc: DocumentInfo, commit: str | None = None
) -> TargetResult:
    target, family = doc.target, doc.family
    all_series = chip_series(source)
    excluded = sorted(
        {x for name in doc.part_numbers for x in excluded_prefixes(name, all_series)}
        - set(doc.part_numbers)
    )
    columns, summary = parse_summary(source, target)
    id_revs, id_fields = parse_revision_identification(source, target)
    if columns != id_revs:
        raise ImportErrorReport(
            f"{doc.series}: summary columns {columns} differ from identification table {id_revs}"
        )

    keys = errata_files(source, target)
    if set(keys) != set(summary):
        raise ImportErrorReport(
            f"{doc.series}: conf_common.py lists {sorted(set(keys) - set(summary))} not in summary; "
            f"summary lists {sorted(set(summary) - set(keys))} not in conf_common.py"
        )

    editorial = load_editorial(target)
    result = TargetResult(
        target,
        family,
        None,
        build_revision_map(doc, id_revs, id_fields, excluded, commit),
    )
    records = []
    for key in keys:
        e = parse_erratum(source, key, target)
        row = summary[key]
        e.category, e.partial = row.category, row.partial
        if row.affected != e.affected:
            raise ImportErrorReport(
                f"{e.path}: tags for {target} {e.affected} differ from summary table {row.affected}"
            )
        if row.vendor_ref and row.vendor_ref != e.vendor_ref:
            raise ImportErrorReport(
                f"{e.path}: heading says {e.vendor_ref}, summary says {row.vendor_ref}"
            )
        for r in e.affected + ([e.fixed_in] if e.fixed_in else []):
            if r not in columns:
                raise ImportErrorReport(
                    f"{e.path}: revision {r} is not a {doc.series} revision"
                )
        result.errata.append(e)
        ed = editorial.get(key)
        if ed is None:
            result.missing_editorial.append(e)
            continue
        if ed["reviewed_source"] != e.sha256:
            result.stale.append((e, str(ed["reviewed_source"])))
        if e.partial and not ed.get("partially_affected_note"):
            result.problems.append(
                f"{key} [{e.vendor_ref}]: summary marks {e.partial} as only partly affected; "
                "add partially_affected_note to the editorial entry"
            )
        records.append(build_record(doc, e, ed, commit))
    result.orphans = sorted(set(editorial) - set(keys))
    if records:
        records.sort(key=lambda r: r["id"])
        result.errata_doc = {
            "schema_version": SCHEMA_VERSION,
            "kind": "errata",
            "records": records,
        }
    return result


def build_record(
    doc: DocumentInfo, e: Erratum, ed: dict[str, Any], commit: str | None = None
) -> dict[str, Any]:
    unverified = list(ed.get("unverified_fields", []))
    if e.fix_kind == "unknown" and "fixed_in_revision" not in unverified:
        unverified.append("fixed_in_revision")
    # Percent-encode the file name: some sources use "%" in it (ESP32-H2 LEDC-253).
    url = f"{doc.base_url}/03-errata-description/{quote(e.key)}.html"
    rec: dict[str, Any] = {
        "id": record_id(doc.family, ed["peripheral"], ed["slug"]),
        "vendor_ref": e.vendor_ref,
        "vendor": VENDOR,
        "family": doc.family,
        "part_numbers": doc.part_numbers,
        "affected_silicon_revisions": list(e.affected),
        "fixed_in_revision": e.fixed_in,
    }
    if e.partial and ed.get("partially_affected_note"):
        rec["partially_affected_revisions"] = list(e.partial)
        rec["partially_affected_note"] = _clean(ed["partially_affected_note"])
    rec["peripheral"] = ed["peripheral"]
    for f in EDITORIAL_RECORD_FIELDS:
        rec[f] = _clean(ed[f])
    if ed.get("impact"):
        rec["impact"] = ed["impact"]
    archive = (
        GITHUB_BLOB.format(
            commit=commit, path=f"03-errata-description/{quote(e.key)}.rst"
        )
        if commit
        else None
    )
    rec["source"] = doc.source(url, e.vendor_ref, archive)
    if unverified:
        rec["unverified_fields"] = unverified
    if ed.get("tags"):
        rec["tags"] = list(ed["tags"])
    return rec


def build_revision_map(
    doc: DocumentInfo,
    revs: list[str],
    fields: list[str],
    excluded: list[str],
    commit: str | None = None,
) -> dict[str, Any]:
    notes = (
        "Bits per the document: " + ", ".join(fields) + ". In ESP-IDF, "
        "esp_chip_info_t.revision and efuse_hal_chip_revision() give major*100+minor "
        "(e.g. 301 = v3.1); esptool prints 'revision vM.X'."
    )
    if len(notes) > 300:
        raise ImportErrorReport(
            f"{doc.series}: id_source.notes would exceed 300 characters"
        )
    out: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "revision_map",
        "vendor": VENDOR,
        "family": doc.family,
        "part_numbers": doc.part_numbers,
    }
    if excluded:
        out["excluded_part_prefixes"] = excluded
    out.update(
        {
            "device_id": None,
            "id_source": {
                "location": "eFuse (chip revision vM.X)",
                "field": "major and minor chip revision",
                "notes": notes,
            },
            "id_encoding": "major_minor_mxx",
            "revisions": [{"name": r, "id_value": r} for r in revs],
            "source": doc.source(
                f"{doc.base_url}/01-chip-identification/index.html",
                "Chip Revision Identification",
                GITHUB_BLOB.format(
                    commit=commit,
                    path=f"01-chip-identification/{doc.target}/efuse-field-identification.rst",
                )
                if commit
                else None,
            ),
        }
    )
    return out


def _clean(value: Any) -> Any:
    """Collapse whitespace in editorial strings so folded YAML does not leak newlines."""
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, list):
        return [_clean(v) for v in value]
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    return value


# --------------------------------------------------------------------------- #
# Output, diff and report
# --------------------------------------------------------------------------- #

HEADER = """\
# Generated by importers/espressif/esp_errata_import.py from
# https://github.com/espressif/esp-chip-errata (commit {commit}).
# {title} {version} ({date}).
# Facts come from that document; all text is our own summary (see
# importers/espressif/editorial/{target}.yaml). Do not edit by hand.
# excluded_part_prefixes (revision maps): other series named in the source's
# docs/conf_common.py (idf_target_to_chip_series) and .lbcf.yml
# (soc_series_base_filter; e.g. ESP32-C2 for "ESP32-C2 (ESP8684) Series SoC Errata").
# License: CC BY-SA 4.0 (see data/espressif/LICENSE).
"""


class _Dumper(yaml.SafeDumper):
    pass


def _str_presenter(dumper: yaml.SafeDumper, data: str) -> yaml.Node:
    return dumper.represent_scalar("tag:yaml.org,2002:str", data)


_Dumper.add_representer(str, _str_presenter)


def dump_yaml(doc: dict[str, Any], header: str) -> str:
    body = yaml.dump(
        doc,
        Dumper=_Dumper,
        sort_keys=False,
        allow_unicode=True,
        width=100,
        default_flow_style=False,
    )
    return header + body


def output_paths(data_dir: Path, family: str, target: str) -> tuple[Path, Path]:
    d = data_dir / VENDOR / family
    return d / f"errata-esp-chip-errata-{target}.yaml", d / f"revisions-{target}.yaml"


def diff_records(
    old: list[dict[str, Any]], new: list[dict[str, Any]]
) -> dict[str, list[Any]]:
    o = {r["id"]: r for r in old}
    n = {r["id"]: r for r in new}
    changed = []
    for rid in sorted(set(o) & set(n)):
        fields = [
            k
            for k in sorted(set(o[rid]) | set(n[rid]))
            if o[rid].get(k) != n[rid].get(k)
        ]
        if fields:
            changed.append((rid, fields))
    return {
        "new": sorted(set(n) - set(o)),
        "changed": changed,
        "removed": sorted(set(o) - set(n)),
        "unchanged": sorted(rid for rid in set(o) & set(n) if o[rid] == n[rid]),
    }


def _load_existing(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_NoDateLoader)


class _NoDateLoader(yaml.SafeLoader):
    pass


_NoDateLoader.yaml_implicit_resolvers = {
    ch: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for ch, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def source_commit(source: Path) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(source), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def run(
    source: Path, data_dir: Path, targets: list[str], write: bool, allow_stale: bool
) -> int:
    docs = read_documents(source)
    commit = source_commit(source)
    needs_human = False
    for target in targets:
        doc = docs[target]
        res = build_target(source, doc, None if commit == "unknown" else commit)
        errata_path, rev_path = output_paths(data_dir, doc.family, target)
        old = _load_existing(errata_path)
        new_records = res.errata_doc["records"] if res.errata_doc else []
        d = diff_records(old["records"] if old else [], new_records)
        old_rev = _load_existing(rev_path)

        print(
            f"== {doc.series}: {doc.title} {doc.version} ({doc.date}), {len(res.errata)} errata in source"
        )
        print(
            f"   records: {len(d['new'])} new, {len(d['changed'])} changed, "
            f"{len(d['removed'])} removed, {len(d['unchanged'])} unchanged"
        )
        for rid in d["new"]:
            print(f"   NEW      {rid}")
        for rid, fields in d["changed"]:
            print(f"   CHANGED  {rid}: {', '.join(fields)}")
        for rid in d["removed"]:
            print(f"   REMOVED  {rid}")
        if old_rev != res.revision_doc:
            print(
                f"   REVISION MAP {'NEW' if old_rev is None else 'CHANGED'}: "
                f"{[r['name'] for r in res.revision_doc['revisions']]}"
            )
        for e in res.missing_editorial:
            needs_human = True
            print(
                f"   MISSING EDITORIAL {e.key} [{e.vendor_ref}] {e.heading!r} (not written)"
            )
        for e, was in res.stale:
            print(
                f"   STALE    {e.key} [{e.vendor_ref}]: source changed since review "
                f"({was[:12]} -> {e.sha256[:12]}); re-read it, update the entry, then --stamp"
            )
        if res.stale and not allow_stale:
            needs_human = True
        for msg in res.problems:
            needs_human = True
            print(f"   NEEDS NOTE {msg}")
        for k in res.orphans:
            needs_human = True
            print(f"   ORPHAN   editorial entry {k} has no source file for {target}")

        if write:
            header = HEADER.format(
                commit=commit,
                title=doc.title,
                version=doc.version,
                date=doc.date,
                target=target,
            )
            errata_path.parent.mkdir(parents=True, exist_ok=True)
            rev_path.write_text(dump_yaml(res.revision_doc, header), encoding="utf-8")
            if res.errata_doc:
                errata_path.write_text(
                    dump_yaml(res.errata_doc, header), encoding="utf-8"
                )
            elif errata_path.exists():
                errata_path.unlink()
            print(
                f"   wrote {rev_path.relative_to(data_dir.parent) if data_dir.parent in rev_path.parents else rev_path}"
            )
    if not write:
        print("(report only; pass --write to update the data files)")
    return 1 if needs_human else 0


UPSTREAM_URL = "https://github.com/espressif/esp-chip-errata.git"


def fetch_source(ref: str, into: Path) -> Path:
    """Shallow-clone esp-chip-errata at ``ref`` (branch or tag) into ``into``/esp-chip-errata."""
    dest = into / "esp-chip-errata"
    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--quiet",
                "--depth",
                "1",
                "--branch",
                ref,
                UPSTREAM_URL,
                str(dest),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise ImportErrorReport(
            "git is not installed; use --source with a checkout"
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise ImportErrorReport(
            f"could not clone {UPSTREAM_URL} at {ref!r}: {exc.stderr.strip()}"
        ) from exc
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument(
        "--source",
        type=Path,
        help="checkout of espressif/esp-chip-errata",
    )
    where.add_argument(
        "--fetch",
        nargs="?",
        const="master",
        metavar="REF",
        help="clone esp-chip-errata at REF (default: master) into a temporary "
        "directory and use it as the source",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="mcu-errata-mcp data directory",
    )
    parser.add_argument(
        "--target",
        action="append",
        choices=sorted(TARGETS),
        help="limit to these targets",
    )
    parser.add_argument(
        "--write", action="store_true", help="write YAML files (default: report only)"
    )
    parser.add_argument(
        "--allow-stale",
        action="store_true",
        help="do not fail on STALE editorial entries",
    )
    parser.add_argument(
        "--stamp",
        nargs="+",
        metavar="KEY",
        help="mark editorial entries as reviewed against the current source "
        "(KEY like esp32/gpio-edge-interrupts; with one --target for shared/ keys)",
    )
    args = parser.parse_args(argv)
    if args.fetch is None:
        return _main(args)
    with tempfile.TemporaryDirectory(prefix="esp-chip-errata-") as tmp:
        try:
            args.source = fetch_source(args.fetch, Path(tmp))
        except ImportErrorReport as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"fetched {UPSTREAM_URL} at {args.fetch} ({source_commit(args.source)})")
        return _main(args)


def _main(args: argparse.Namespace) -> int:
    targets = args.target or list(TARGETS)
    try:
        if args.stamp:
            for key in args.stamp:
                path = (
                    args.source / "docs" / "en" / "03-errata-description" / f"{key}.rst"
                )
                sha = hashlib.sha256(path.read_bytes()).hexdigest()
                for t in targets:
                    if (EDITORIAL_DIR / f"{t}.yaml").exists() and key in load_editorial(
                        t
                    ):
                        stamp(t, key, sha)
                        print(f"stamped {t}:{key} = {sha[:12]}")
            return 0
        return run(args.source, args.data_dir, targets, args.write, args.allow_stale)
    except ImportErrorReport as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
