#!/usr/bin/env python3
"""Check that data/st still matches the ST errata sheets it cites.

For every ST document cited in ``data/st/`` (``source.document_id``), this
reads the current sheet from the cited ``source.url``, indexes it with
``es_index.py`` and compares it with the data:

* the sheet's revision (cover line "ESxxxx - Rev N - Month YYYY") against the
  ``document_revision`` the records cite;
* the erratum sections (2.x.y) in the sheet against the sections of the
  records, so added or removed errata are listed by number.

Nothing is written. A difference is a warning for a person, who then reads the
new revision and updates the records by hand.

    python importers/st/st_freshness.py                       # fetch from st.com
    python importers/st/st_freshness.py --text ES0182=es0182.txt  # offline, from pdftotext -layout output

Exit status: 0 when every sheet matches, 1 when a sheet differs, 2 when a
sheet could not be fetched or read.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import tempfile
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

USER_AGENT = (
    "mcu-errata-mcp-st-freshness (+https://github.com/BLogic-Microelectronic/mcu-errata-mcp)"
)


def _load_es_index():
    spec = importlib.util.spec_from_file_location("es_index", HERE / "es_index.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["es_index"] = module  # dataclasses look the module up
    spec.loader.exec_module(module)
    return module


es_index = _load_es_index()


def _load_st_table():
    spec = importlib.util.spec_from_file_location("st_table", HERE / "st_table.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["st_table"] = module
    spec.loader.exec_module(module)
    return module


st_table = _load_st_table()


@dataclass
class Cited:
    """What data/st says about one ST document."""

    document_id: str
    revisions: set[str] = field(default_factory=set)
    urls: set[str] = field(default_factory=set)
    sections: set[str] = field(default_factory=set)  # from errata records only


@dataclass
class Result:
    document_id: str
    problems: list[str]
    error: str | None = None


def cited_documents(data_dir: Path) -> dict[str, Cited]:
    from mcu_errata_mcp.core import load_dataset

    ds = load_dataset(data_dir)
    docs: dict[str, Cited] = defaultdict(lambda: Cited(""))
    for r in ds.records:
        if r.vendor != "st":
            continue
        c = docs[r.source.document_id]
        c.document_id = r.source.document_id
        c.revisions.add(r.source.document_revision)
        c.urls.add(r.source.url)
        c.sections.add(r.source.section)
    for chip in ds.chips("st"):
        src = chip.revision_map.source
        if src.document_id in docs:
            docs[src.document_id].revisions.add(src.document_revision)
    return dict(docs)


def _section_key(section: str) -> tuple[int, ...]:
    return tuple(int(p) for p in section.split(".") if p.isdigit())


def compare(cited: Cited, text: str) -> list[str]:
    """Differences between the data and the sheet's text (empty when current)."""
    idx = es_index.index_text(text)
    if idx.document_id is None or idx.document_revision is None:
        raise ValueError("no cover line 'ESxxxx - Rev N - Month YYYY' in the sheet")
    problems: list[str] = []
    if idx.document_id != cited.document_id:
        problems.append(
            f"the cited URL serves {idx.document_id}, not {cited.document_id}"
        )
    if cited.revisions != {idx.document_revision}:
        problems.append(
            f"data cites revision {', '.join(sorted(cited.revisions))}; "
            f"the sheet is now Rev {idx.document_revision} ({idx.cover_month})"
        )
    in_sheet = {e.section for e in idx.errata}
    # New limitations are read from Table 3, which lists each one once and
    # leaves out the documentation errata of Table 4; the section headings
    # repeat some numbers and include those documentation errata. A sheet
    # without a Table 3 falls back to the headings.
    in_table = set(st_table.limitations(text)) or in_sheet
    added = sorted(in_table - cited.sections, key=_section_key)
    removed = sorted(cited.sections - in_sheet, key=_section_key)
    if added:
        problems.append(f"sections in the sheet with no record: {', '.join(added)}")
    if removed:
        problems.append(
            f"records whose section is not in the sheet: {', '.join(removed)}"
        )
    return problems


def fetch_text(url: str, timeout: float = 60.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "sheet.pdf"
        pdf.write_bytes(data)
        return es_index.pdf_to_text(pdf)


def check(
    data_dir: Path, texts: dict[str, Path], only: set[str] | None = None
) -> list[Result]:
    results: list[Result] = []
    for doc_id, cited in sorted(cited_documents(data_dir).items()):
        if only and doc_id not in only:
            continue
        try:
            if doc_id in texts:
                text = texts[doc_id].read_text(encoding="utf-8")
            elif len(cited.urls) == 1:
                text = fetch_text(next(iter(cited.urls)))
            else:
                raise ValueError(f"records cite {len(cited.urls)} different URLs")
            results.append(Result(doc_id, compare(cited, text)))
        except (OSError, urllib.error.URLError, ValueError, SystemExit) as exc:
            results.append(Result(doc_id, [], error=str(exc)))
    return results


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
    ap.add_argument(
        "--text",
        action="append",
        default=[],
        metavar="DOCUMENT_ID=PATH",
        help="use this pdftotext -layout output instead of fetching the sheet",
    )
    ap.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="DOCUMENT_ID",
        help="check only this sheet (repeatable); default: every cited sheet",
    )
    args = ap.parse_args(argv)
    texts = _parse_text_args(args.text)

    results = check(args.data, texts, set(args.only))
    if not results:
        print("no ST documents cited in the data")
        return 0
    status = 0
    for r in results:
        if r.error:
            print(f"{r.document_id}: could not check: {r.error}")
            status = 2
        elif r.problems:
            print(f"{r.document_id}: differs from the data")
            for p in r.problems:
                print(f"  - {p}")
            status = max(status, 1)
        else:
            print(f"{r.document_id}: current")
    return status


if __name__ == "__main__":
    sys.exit(main())
