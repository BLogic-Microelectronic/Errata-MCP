#!/usr/bin/env python3
"""Check that data/ti still matches the TI errata documents it cites.

For every TI document cited in ``data/ti/`` (``source.document_id``, a
literature number such as SLAZ742), this reads the current PDF from the cited
``source.url``, turns it into text with ``pdftotext -layout`` and compares it
with the data:

* the document's revision: the letter after the literature number on the
  pages ("SLAZ742H"), against the ``document_revision`` the records cite;
* the advisory ids (``ADC_ERR_01`` and the like) in the document against the
  ``vendor_ref`` of the records, so added or removed advisories are listed.
  MSP430 ids (``BCL12``) have no fixed pattern in running text, so for them
  the rows of the advisory tables (``ti_table.py``) are taken.

Nothing is written. A difference is a warning for a person, who then reads the
new revision and updates the records by hand.

    python importers/ti/ti_freshness.py                          # fetch from ti.com
    python importers/ti/ti_freshness.py --text SLAZ742=slaz742.txt  # offline, from pdftotext -layout output

Exit status: 0 when every document matches, 1 when a document differs, 2 when
a document could not be fetched or read.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))


def _load_ti_table():
    path = Path(__file__).resolve().parent / "ti_table.py"
    spec = importlib.util.spec_from_file_location("mcu_errata_mcp_ti_table", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up
    spec.loader.exec_module(module)
    return module


ti_table = _load_ti_table()

USER_AGENT = (
    "mcu-errata-mcp-ti-freshness (+https://github.com/BLogic-Microelectronic/mcu-errata-mcp)"
)
# Module names may hold underscores ("RTC_A_ERR_02").
ADVISORY_RE = re.compile(r"\b([A-Z][A-Z0-9_]*?_ERR_\d+)\b")
# Errata notes such as "I2C_ERR_01 does not affect this device": the id is
# listed for the family but has no check mark for this device.
NOT_AFFECTED_RE = re.compile(
    r"\b([A-Z][A-Z0-9_]*?_ERR_\d+)\s+does\s+not\s+affect\s+this\s+device\b"
)
# Ids a document only mentions in passing, checked by hand per revision. A new
# revision of the document drops out of this table and is checked again.
MENTIONED_ONLY: dict[tuple[str, str], dict[str, str]] = {
    ("SLAZ741", "E"): {
        "GPIO_ERR_05": "named only inside GPIO_ERR_06's workaround (checked 2026-12-13)",
    },
}


class Cited(NamedTuple):
    """What data/ti says about one TI document."""

    document_id: str
    revisions: frozenset[str]
    urls: frozenset[str]
    advisories: frozenset[str]  # vendor_ref of the errata records


class Result(NamedTuple):
    document_id: str
    problems: list[str]
    error: str | None = None


def cited_documents(data_dir: Path) -> dict[str, Cited]:
    from mcu_errata_mcp.core import load_dataset

    ds = load_dataset(data_dir)
    revs: dict[str, set[str]] = {}
    urls: dict[str, set[str]] = {}
    refs: dict[str, set[str]] = {}
    ti_titles: dict[str, dict[str, str]] = {}
    for r in ds.records:
        if r.vendor != "ti":
            continue
        d = r.source.document_id
        revs.setdefault(d, set()).add(r.source.document_revision)
        urls.setdefault(d, set()).add(r.source.url)
        # "CRC/CRCP_ERR_01" names one advisory for two modules; the id is the
        # part after the slash, which is what the advisory pattern finds.
        # C2000 advisories have no ids; their titles come from titles/<doc>.yaml.
        titles = ti_titles.setdefault(d, ti_table.record_titles(d))
        if r.id in titles:
            refs.setdefault(d, set()).add(titles[r.id])
        else:
            refs.setdefault(d, set()).add(r.vendor_ref.rpartition("/")[2])
    for chip in ds.chips("ti"):
        src = chip.revision_map.source
        if src.document_id in revs:
            revs[src.document_id].add(src.document_revision)
    return {
        d: Cited(d, frozenset(revs[d]), frozenset(urls[d]), frozenset(refs[d]))
        for d in revs
    }


def document_revision(document_id: str, text: str) -> str | None:
    """The revision letter that follows the literature number most often.

    TI prints the literature number with its revision letter on every page
    ("SLAZ742H"); the revision history also names older letters, but fewer
    times, so the most frequent letter is the current one. After "Z" TI uses
    two letters ("SLAZ314AD"). ``"-"`` stands for a first edition that has no
    letter yet.
    """
    found = re.findall(rf"\b{re.escape(document_id)}([A-Z]{{0,2}})\b", text)
    if not found:
        return None
    letter = Counter(found).most_common(1)[0][0]
    return letter or "-"


_ARM_REVISION_RE = re.compile(r"\bDocument Revision\s+(\d+(?:\.\d+)*)\b")


def arm_notice_revision(text: str) -> str | None:
    """The revision an Arm errata notice prints ("Document Revision 3.0").

    SPMZ637 is Arm's own notice, which TI serves under its literature number
    but never prints with a revision letter.
    """
    found = _ARM_REVISION_RE.findall(text)
    return Counter(found).most_common(1)[0][0] if found else None


def _key(advisory: str) -> tuple[str, int]:
    """Sort by module, then number: "ADC_ERR_02" < "ADC_ERR_10", "TA12" < "TAB22"."""
    m = re.match(r"^(.*?)_?(\d+)$", advisory)
    return (m.group(1), int(m.group(2))) if m else (advisory, -1)


def compare(cited: Cited, text: str) -> list[str]:
    """Differences between the data and the document's text (empty when current)."""
    if ti_table.is_arm_notice(text):
        rev = arm_notice_revision(text)
        if rev is None:
            raise ValueError(f"{cited.document_id}: no Arm document revision found")
    else:
        rev = document_revision(cited.document_id, text)
        if rev is None:
            raise ValueError(f"the text never names {cited.document_id}")
    problems: list[str] = []
    if cited.revisions != {rev}:
        problems.append(
            f"data cites revision {', '.join(sorted(cited.revisions))}; "
            f"the document is now {cited.document_id}"
            f"{rev if rev.isalpha() else '' if rev == '-' else ' revision ' + rev}"
        )
    in_doc = set(ADVISORY_RE.findall(text))
    # MSP430 ids (BCL12) and C2000 titles come from the advisory tables; _ERR_
    # ids keep the running-text search above, which already handles their quirks.
    in_doc |= {a for a in ti_table.matrix(text).rows if "_ERR_" not in a}
    in_doc -= set(NOT_AFFECTED_RE.findall(text)) - cited.advisories
    in_doc -= set(MENTIONED_ONLY.get((cited.document_id, rev), {})) - cited.advisories
    # A table cell can wrap an id over two lines ("MATHACL_ERR_0" / "1"); an id
    # that is the start of a longer one with the same name is such a fragment.
    known = in_doc | cited.advisories
    in_doc = {a for a in in_doc if not any(b != a and b.startswith(a) for b in known)}
    added = sorted(in_doc - cited.advisories, key=_key)
    removed = sorted(cited.advisories - in_doc, key=_key)
    if added:
        problems.append(
            f"advisories in the document with no record: {', '.join(added)}"
        )
    if removed:
        problems.append(
            f"records whose advisory is not in the document: {', '.join(removed)}"
        )
    return problems


def pdf_to_text(path: Path) -> str:
    try:
        out = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise SystemExit("pdftotext not found; install poppler-utils") from exc
    return out.stdout


def fetch_text(url: str, timeout: float = 60.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    if not data.startswith(b"%PDF-"):
        raise ValueError("the cited URL did not serve a PDF file")
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "errata.pdf"
        pdf.write_bytes(data)
        return pdf_to_text(pdf)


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
        help="use this pdftotext -layout output instead of fetching the document",
    )
    ap.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="DOCUMENT_ID",
        help="check only this document (repeatable); default: every cited document",
    )
    args = ap.parse_args(argv)
    results = check(args.data, _parse_text_args(args.text), set(args.only))
    if not results:
        print("no TI documents cited in the data")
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
