#!/usr/bin/env python3
"""Check ST and TI records against the summary tables of the PDFs they cite.

Every ST and TI document in ``sources/`` is a PDF with a recorded SHA-256. This
script reads each file (from a cache directory, or downloaded with
``--fetch``), refuses any file whose SHA-256 differs from the manifest, and
compares the records with the document's own summary table:

ST (Table 3, "Summary of device limitations", see ``st/st_table.py``)
  * every row has a record and every record's section has a row;
  * a record's ``affected_silicon_revisions`` are the revisions whose cell is
    not "-";
  * its ``workaround.status`` matches the cell letters (A available, P partial,
    N none);
  * its ``fixed_in_revision``, when set, is a revision whose cell is "-".

TI (the advisory tables, see ``ti/ti_table.py``)
  * every advisory with a check mark has a record and every record's advisory
    has a row;
  * a record's ``affected_silicon_revisions`` are the revisions its row marks.

A record that marks ``affected_silicon_revisions`` (or ``workaround``) as
unverified may differ from the table on that field: a person already found
the document unclear there, and the difference is printed as a note. A record
whose section or advisory has no row must mark its revisions unverified for the
same reason.

The pull-request check runs this with ``--changed-since`` the base commit: a
document whose file cannot be fetched, or whose file changed under the same
link, is an error only when the pull request changes that document's records,
its manifest entry or this checker; otherwise it is a warning, and the weekly
"Source files check" reports the changed file.

    python importers/source_tables.py --pdf-dir .cache/source-pdfs --fetch
    python importers/source_tables.py --pdf-dir DIR --changed-since origin/main
    python importers/source_tables.py --text ES0182=es0182.txt   # pdftotext output

Exit status: 0 when every record matches, 1 when a record differs from its
table, 2 when a document that had to be checked could not be read.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

USER_AGENT = (
    "mcu-errata-mcp-source-tables (+https://github.com/BLogic-Microelectronic/mcu-errata-mcp)"
)
VENDORS = ("st", "ti")
CHECKER_FILES = {
    "importers/source_tables.py",
    "importers/st/st_table.py",
    "importers/ti/ti_table.py",
}


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


st_table = _load_module("st_table", HERE / "st" / "st_table.py")
ti_table = _load_module("ti_table", HERE / "ti" / "ti_table.py")
sources = _load_module("errata_sources", HERE / "sources.py")


@dataclass
class Report:
    document_id: str
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    error: str | None = None
    required: bool = True


def records_by_document(data_dir: Path) -> dict[str, list[Any]]:
    from mcu_errata_mcp.core import load_dataset

    out: dict[str, list[Any]] = defaultdict(list)
    for r in load_dataset(data_dir).records:
        if r.vendor in VENDORS:
            out[r.source.document_id].append(r)
    return dict(out)


def _differs(field_name: str, record: Any, message: str, report: Report) -> None:
    if field_name in record.unverified_fields:
        report.notes.append(f"{message} (marked unverified)")
    else:
        report.problems.append(message)


def _section_key(section: str) -> tuple[int, ...]:
    return tuple(int(p) for p in section.split(".") if p.isdigit())


def check_st(
    doc: dict[str, Any], records: list[Any], text: str, report: Report
) -> None:
    key = (doc["document_id"], str(doc["document_revision"]))
    columns = st_table.COLUMNS.get(key)
    if columns is None:
        report.problems.append(
            f"no Table 3 columns are listed for {key[0]} Rev {key[1]} in importers/st/st_table.py"
        )
        return
    rows = st_table.limitations(text)
    if not rows:
        report.problems.append("no Table 3 rows found in the document")
        return
    part_columns = st_table.PART_COLUMNS.get(key)
    if part_columns is not None:
        _check_st_part_columns(rows, columns, part_columns, records, report)
        return
    by_section: dict[str, list[Any]] = defaultdict(list)
    for r in records:
        by_section[r.source.section].append(r)
    for section in sorted(set(rows) - set(by_section), key=_section_key):
        report.problems.append(f"Table 3 row {section} has no record")
    for section, recs in sorted(by_section.items(), key=lambda kv: _section_key(kv[0])):
        for r in recs:
            if section not in rows:
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id}: section {section} has no Table 3 row",
                    report,
                )
                continue
            cells = rows[section]
            if len(cells) != len(columns):
                report.problems.append(
                    f"Table 3 row {section}: read {len(cells)} status cells, "
                    f"expected {len(columns)}"
                )
                continue
            table_revs = st_table.affected(cells, columns)
            if set(table_revs) != set(r.affected_silicon_revisions):
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id} ({section}): affected revisions {', '.join(r.affected_silicon_revisions)}; "
                    f"Table 3 marks {', '.join(table_revs) or 'none'} ({' '.join(cells)})",
                    report,
                )
            table_partial = st_table.partly_affected(cells, columns)
            partial = list(getattr(r, "partially_affected_revisions", None) or [])
            if set(table_partial) != set(partial):
                _differs(
                    "partially_affected_revisions",
                    r,
                    f"{r.id} ({section}): partly affected {', '.join(partial) or 'none'}; "
                    f"Table 3 marks {', '.join(table_partial) or 'none'} as fixed within "
                    f"the revision ({' '.join(cells)})",
                    report,
                )
            statuses = {
                st_table.WORKAROUND_STATUS[st_table.status_letter(c)] for c in cells if c != "-"
            }
            status = (
                r.workaround.status.value
                if hasattr(r.workaround.status, "value")
                else str(r.workaround.status)
            )
            if statuses and status not in statuses:
                _differs(
                    "workaround",
                    r,
                    f"{r.id} ({section}): workaround status {status}; Table 3 cells {' '.join(cells)}",
                    report,
                )
            if r.fixed_in_revision is not None:
                col = next(
                    (i for i, c in enumerate(columns) if str(r.fixed_in_revision) in c),
                    None,
                )
                if col is None or cells[col] != "-":
                    _differs(
                        "fixed_in_revision",
                        r,
                        f"{r.id} ({section}): fixed in {r.fixed_in_revision}, but Table 3 "
                        f"does not mark that revision as not applicable ({' '.join(cells)})",
                        report,
                    )


def _check_st_part_columns(
    rows: dict[str, list[str]],
    columns: list[list[str]],
    part_columns: list[list[str]],
    records: list[Any],
    report: Report,
) -> None:
    """Table 3 with one column per part group (see ``st_table.PART_COLUMNS``).

    A record's part numbers pick its columns: each column whose parts it
    names. It must name no column only in part, its columns must all be marked
    (not "-"), and its revisions and workaround status are checked against
    those columns. Every marked column of a row must be covered by a record.
    """
    by_section: dict[str, list[Any]] = defaultdict(list)
    for r in records:
        by_section[r.source.section].append(r)
    for section in sorted(set(rows) - set(by_section), key=_section_key):
        report.problems.append(f"Table 3 row {section} has no record")
    for section, recs in sorted(by_section.items(), key=lambda kv: _section_key(kv[0])):
        if section not in rows:
            for r in recs:
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id}: section {section} has no Table 3 row",
                    report,
                )
            continue
        cells = rows[section]
        if len(cells) != len(columns):
            report.problems.append(
                f"Table 3 row {section}: read {len(cells)} status cells, expected {len(columns)}"
            )
            continue
        covered: set[int] = set()
        for r in recs:
            parts = set(r.part_numbers)
            cols = [i for i, p in enumerate(part_columns) if set(p) <= parts]
            named = {p for i in cols for p in part_columns[i]}
            if named != parts:
                report.problems.append(
                    f"{r.id} ({section}): part numbers {', '.join(sorted(parts - named))} "
                    "are not a Table 3 column of this sheet"
                )
                continue
            covered.update(cols)
            unmarked = [i for i in cols if cells[i] == "-"]
            if unmarked:
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id} ({section}): names {', '.join(p for i in unmarked for p in part_columns[i])}, "
                    f"which Table 3 marks \"-\" ({' '.join(cells)})",
                    report,
                )
            sub_cells = [cells[i] for i in cols]
            sub_columns = [columns[i] for i in cols]
            table_revs = set(st_table.affected(sub_cells, sub_columns))
            if table_revs != set(r.affected_silicon_revisions):
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id} ({section}): affected revisions {', '.join(r.affected_silicon_revisions)}; "
                    f"Table 3 marks {', '.join(sorted(table_revs)) or 'none'} for its parts ({' '.join(cells)})",
                    report,
                )
            statuses = {
                st_table.WORKAROUND_STATUS[st_table.status_letter(c)] for c in sub_cells if c != "-"
            }
            status = (
                r.workaround.status.value
                if hasattr(r.workaround.status, "value")
                else str(r.workaround.status)
            )
            if statuses and status not in statuses:
                _differs(
                    "workaround",
                    r,
                    f"{r.id} ({section}): workaround status {status}; Table 3 cells {' '.join(sub_cells)}",
                    report,
                )
        missing = [i for i, c in enumerate(cells) if c != "-" and i not in covered]
        if missing:
            report.problems.append(
                f"Table 3 row {section}: no record names "
                f"{', '.join(p for i in missing for p in part_columns[i])} ({' '.join(cells)})"
            )


def check_ti(
    doc: dict[str, Any], records: list[Any], text: str, report: Report
) -> None:
    table = ti_table.matrix(text)
    report.problems.extend(table.problems)
    report.notes.extend(table.notes)
    if not table.rows:
        report.problems.append("no advisory table rows found in the document")
        return
    titles = ti_table.record_titles(doc["document_id"])
    by_ref: dict[str, list[Any]] = defaultdict(list)
    for r in records:
        by_ref[ti_table.advisory_of(r, titles)].append(r)
    for advisory, revs in sorted(table.rows.items()):
        if revs and advisory not in by_ref:
            report.problems.append(
                f"{advisory} is marked for {', '.join(revs)} in the table and has no record"
            )
    for ref, recs in sorted(by_ref.items()):
        for r in recs:
            if ref not in table.rows:
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id}: {ref or 'no vendor_ref'} has no row in the advisory tables",
                    report,
                )
                continue
            revs = table.rows[ref]
            if set(revs) != set(r.affected_silicon_revisions):
                _differs(
                    "affected_silicon_revisions",
                    r,
                    f"{r.id} ({ref}): affected revisions {', '.join(r.affected_silicon_revisions)}; "
                    f"the table marks {', '.join(revs) or 'none'}",
                    report,
                )


CHECKS = {"st": check_st, "ti": check_ti}


def pdf_to_text(path: Path) -> str:
    try:
        out = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"],
            check=True,
            capture_output=True,
        )
    except FileNotFoundError as exc:
        raise OSError("pdftotext (poppler-utils) is not installed") from exc
    except subprocess.CalledProcessError as exc:
        raise OSError(
            f"pdftotext failed: {exc.stderr.decode(errors='replace').strip()}"
        ) from exc
    return out.stdout.decode("utf-8", errors="replace")


def cached_pdf(doc: dict[str, Any], pdf_dir: Path, fetch: bool) -> Path:
    """The document's PDF in pdf_dir, downloaded first when allowed.

    The file name carries the recorded SHA-256, and a file is used only when
    its own SHA-256 is that value.
    """
    sha = doc.get("sha256")
    if not sha:
        raise ValueError("no sha256 recorded in sources/")
    path = pdf_dir / f"{doc['document_id']}-{sha[:16]}.pdf"
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == sha:
        return path
    if not fetch:
        raise OSError(f"{path.name} is not in {pdf_dir}")
    req = urllib.request.Request(doc["url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = resp.read()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise ValueError(
            f"the file at the cited URL now has SHA-256 {got[:16]}..., not the recorded "
            f"{sha[:16]}...: the vendor changed it under the same link"
        )
    pdf_dir.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def changed_documents(
    base: str, manifest: dict[str, list[dict[str, Any]]]
) -> set[str] | None:
    """Documents whose check a change since ``base`` makes required.

    None means every document (the checker itself or the manifest changed).
    """
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    docs: set[str] = set()
    ids = {d["document_id"] for v in VENDORS for d in manifest.get(v, [])}
    for name in out:
        if name in CHECKER_FILES or name in {f"sources/{v}.yaml" for v in VENDORS}:
            return None
        if name.startswith("importers/ti/titles/") and name.endswith(".yaml"):
            docs.add(Path(name).stem)  # a record-to-title map of one document
            continue
        if not name.startswith(tuple(f"data/{v}/" for v in VENDORS)):
            continue
        path = REPO_ROOT / name
        if not path.exists():
            return None  # a removed data file: check everything
        text = path.read_text(encoding="utf-8")
        docs.update(
            i
            for i in ids
            if f"document_id: {i}\n" in text or f"document_id: '{i}'" in text
        )
    return docs


def run(
    data_dir: Path,
    pdf_dir: Path | None,
    fetch: bool,
    texts: dict[str, Path],
    required: set[str] | None,
    only: set[str],
) -> list[Report]:
    manifest = sources.load_manifest(REPO_ROOT / "sources")
    records = records_by_document(data_dir)
    reports: list[Report] = []
    for vendor in VENDORS:
        for doc in manifest.get(vendor, []):
            doc_id = doc["document_id"]
            if only and doc_id not in only:
                continue
            if doc_id not in records:
                # Cited only as a revision map's id_value_source (P22), such as
                # an ST reference manual: there is no summary table to compare.
                continue
            report = Report(doc_id, required=required is None or doc_id in required)
            reports.append(report)
            try:
                if doc_id in texts:
                    text = texts[doc_id].read_text(encoding="utf-8")
                elif pdf_dir is not None:
                    text = pdf_to_text(cached_pdf(doc, pdf_dir, fetch))
                elif fetch:
                    with tempfile.TemporaryDirectory() as tmp:
                        text = pdf_to_text(cached_pdf(doc, Path(tmp), True))
                else:
                    raise OSError("no --text, --pdf-dir or --fetch given for it")
                CHECKS[vendor](doc, records.get(doc_id, []), text, report)
            except (OSError, ValueError, urllib.error.URLError) as exc:
                report.error = str(exc)
    return reports


def _parse_text_args(values: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for v in values:
        doc, sep, path = v.partition("=")
        if not sep or not doc or not path:
            raise SystemExit(f"--text expects DOCUMENT_ID=PATH, got {v!r}")
        out[doc] = Path(path)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=REPO_ROOT / "data")
    ap.add_argument("--pdf-dir", type=Path, help="cache directory for the source PDFs")
    ap.add_argument(
        "--fetch", action="store_true", help="download PDFs missing from --pdf-dir"
    )
    ap.add_argument(
        "--text",
        action="append",
        default=[],
        metavar="DOCUMENT_ID=PATH",
        help="use this pdftotext -layout output for the document",
    )
    ap.add_argument(
        "--changed-since",
        metavar="GIT_REF",
        help="only documents changed since this commit must be readable; others warn",
    )
    ap.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="DOCUMENT_ID",
        help="check only this document",
    )
    ap.add_argument(
        "--github", action="store_true", help="print GitHub Actions annotations"
    )
    args = ap.parse_args(argv)

    required: set[str] | None = None
    if args.changed_since:
        required = changed_documents(
            args.changed_since, sources.load_manifest(REPO_ROOT / "sources")
        )
    reports = run(
        args.data,
        args.pdf_dir,
        args.fetch,
        _parse_text_args(args.text),
        required,
        set(args.only),
    )

    status = 0
    for r in reports:
        if r.error:
            if r.required:
                print(f"{r.document_id}: could not check: {r.error}")
                if args.github:
                    print(f"::error::{r.document_id}: could not check: {r.error}")
                status = 2
            else:
                print(
                    f"{r.document_id}: not checked (unchanged by this change): {r.error}"
                )
                if args.github:
                    print(f"::warning::{r.document_id}: not checked: {r.error}")
            continue
        if r.problems:
            print(f"{r.document_id}: differs from its summary table")
            for p in r.problems:
                print(f"  - {p}")
                if args.github:
                    print(f"::error::{r.document_id}: {p}")
            status = max(status, 1)
        else:
            print(f"{r.document_id}: matches its summary table")
        for n in r.notes:
            print(f"  note: {n}")
    return status


if __name__ == "__main__":
    sys.exit(main())
