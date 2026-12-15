#!/usr/bin/env python3
"""Check that data/nordic still matches the Nordic errata documents it cites.

Nordic's errata documents are web pages on docs.nordicsemi.com: one front page
per document (``.../err_840.html``) that links one page per anomaly
(``anomaly_840_NN.html``). For every Nordic document cited in
``data/nordic/``, this reads the document's front page and compares its
anomaly links with the data:

* an anomaly the page lists that no record of that chip has is reported;
* a record that cites this document for an anomaly the page no longer lists
  is reported.

Older documents of a chip list anomalies that the records cite from the
newest document, so "no record" is judged against every record of the chip,
not only those that cite this document. Configuration pages
(``config_840_NN.html``) are not anomalies and are ignored.

The front page has no version number, so this check cannot see a new version
that changes only an anomaly's text; the version and date stay as recorded in
``sources/nordic.yaml`` and the importers README.

Nothing is written. A difference is a warning for a person, who then reads the
document and updates the records by hand.

    python importers/nordic/nordic_freshness.py                        # fetch from docs.nordicsemi.com
    python importers/nordic/nordic_freshness.py --html nRF52840-Rev3-Errata=err_840.html  # offline

Exit status: 0 when every document matches, 1 when a document differs, 2 when
a page could not be fetched or read.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

USER_AGENT = (
    "mcu-errata-mcp-nordic-freshness "
    "(+https://github.com/BLogic-Microelectronic/mcu-errata-mcp)"
)
PAGE_RE = re.compile(r"anomaly_(\w+?)_(\d+)\.html")
REF_RE = re.compile(r"^Anomaly (\d+)$")


class Cited(NamedTuple):
    """What data/nordic says about one Nordic document."""

    document_id: str
    chip: str  # the tag in the page names: "840" for nRF52840
    front_page: str  # the document's err_<chip>.html
    anomalies: frozenset[int]  # anomalies whose records cite this document
    chip_anomalies: frozenset[int]  # anomalies of every record of this chip


class Result(NamedTuple):
    document_id: str
    problems: list[str]
    error: str | None = None


def cited_documents(data_dir: Path) -> dict[str, Cited]:
    from mcu_errata_mcp.core import load_dataset

    ds = load_dataset(data_dir)
    pages: dict[str, set[str]] = {}
    chips: dict[str, str] = {}
    by_doc: dict[str, set[int]] = {}
    by_chip: dict[str, set[int]] = {}
    for r in ds.records:
        if r.vendor != "nordic":
            continue
        m = PAGE_RE.search(r.source.url)
        n = REF_RE.match(r.vendor_ref)
        if not m or not n:
            raise ValueError(f"{r.id}: not a Nordic anomaly page or reference")
        d, chip = r.source.document_id, m.group(1)
        chips[d] = chip
        pages.setdefault(d, set()).add(r.source.url.rsplit("/", 1)[0])
        by_doc.setdefault(d, set()).add(int(n.group(1)))
        by_chip.setdefault(chip, set()).add(int(n.group(1)))
    out: dict[str, Cited] = {}
    for d, roots in pages.items():
        if len(roots) != 1:
            raise ValueError(f"{d}: records link {len(roots)} different documents")
        chip = chips[d]
        out[d] = Cited(
            d,
            chip,
            f"{next(iter(roots))}/err_{chip}.html",
            frozenset(by_doc[d]),
            frozenset(by_chip[chip]),
        )
    return out


def compare(cited: Cited, html: str) -> list[str]:
    """Differences between the data and the front page (empty when current)."""
    listed = {int(n) for chip, n in PAGE_RE.findall(html) if chip == cited.chip}
    if not listed:
        raise ValueError(f"the page links no anomaly_{cited.chip}_NN.html page")
    problems: list[str] = []
    added = sorted(listed - cited.chip_anomalies)
    removed = sorted(cited.anomalies - listed)
    if added:
        problems.append(
            "anomalies on the page with no record: " + ", ".join(map(str, added))
        )
    if removed:
        problems.append(
            "records whose anomaly the page no longer lists: "
            + ", ".join(map(str, removed))
        )
    return problems


def fetch_html(url: str, timeout: float = 60.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def check(
    data_dir: Path, pages: dict[str, Path], only: set[str] | None = None
) -> list[Result]:
    results: list[Result] = []
    for doc_id, cited in sorted(cited_documents(data_dir).items()):
        if only and doc_id not in only:
            continue
        try:
            if doc_id in pages:
                html = pages[doc_id].read_text(encoding="utf-8")
            else:
                html = fetch_html(cited.front_page)
            results.append(Result(doc_id, compare(cited, html)))
        except (OSError, urllib.error.URLError, ValueError) as exc:
            results.append(Result(doc_id, [], error=str(exc)))
    return results


def _parse_page_args(values: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for v in values:
        doc, sep, path = v.partition("=")
        if not sep or not doc or not path:
            raise SystemExit(f"--html expects DOCUMENT_ID=PATH, got {v!r}")
        out[doc] = Path(path)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=REPO_ROOT / "data")
    ap.add_argument(
        "--html",
        action="append",
        default=[],
        metavar="DOCUMENT_ID=PATH",
        help="use this saved front page instead of fetching it",
    )
    ap.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="DOCUMENT_ID",
        help="check only this document (repeatable); default: every cited document",
    )
    args = ap.parse_args(argv)
    results = check(args.data, _parse_page_args(args.html), set(args.only))
    if not results:
        print("no Nordic documents cited in the data")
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
