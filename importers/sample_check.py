"""Random sample checks: pick records per source document for a person or agent to
compare with the document, and keep the verdicts in the repository.

The CI cross-check compares affected revisions and workaround status with each
document's summary table. It does not read the prose: titles, summaries,
trigger conditions, steps and revision maps can still be wrong. A sample check
reads a few records of a document against the document itself.

    # pick 4 records from each of 15 random ST data files
    uv run python importers/sample_check.py pick --vendor st --docs 15 \\
        --per-doc 4 --seed 20261216 -o reports/sample-checks/2026-12-15-st.yaml

    # pick one record from each of 60 random MSP430 data files
    uv run python importers/sample_check.py pick --vendor ti --family 'msp430*' \\
        --docs 60 --per-doc 1 --seed 2026121860 -o reports/sample-checks/2026-12-18-msp430.yaml

    # pick one record from each of 12 documents added since 2026-12-14
    uv run python importers/sample_check.py pick --since 2026-12-14 \\
        --docs 12 --per-doc 1 --seed 20261215 -o reports/sample-checks/2026-12-15.yaml

    # print each open entry's section from its ST or TI PDF (CI does this)
    uv run python importers/sample_check.py excerpt --pdf-dir .cache/source-pdfs \\
        --fetch reports/sample-checks/2026-12-16-st.yaml

    # after filling in each entry's verdict (match or mismatch) and note
    uv run python importers/sample_check.py summary reports/sample-checks/2026-12-15.yaml

The pick is reproducible: the same data, options and seed give the same
entries. tests/core/test_sample_checks.py checks every report file: the
records still exist, every verdict is filled in correctly, and a record
checked as a match still has the values that were checked.
"""

from __future__ import annotations

import argparse
import fnmatch
import html.parser
import importlib.util
import random
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
# "unverifiable": the document could not settle the checked values (for
# example a summary table whose columns the copy that was read loses). It needs
# a note saying what could not be confirmed, and counts as neither.
VERDICTS = ("match", "mismatch", "unverifiable")


def _loader() -> type:
    return getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def checked_fields(record: dict[str, Any]) -> dict[str, Any]:
    """The values a sample check compares with the document."""
    workaround = record.get("workaround") or {}
    return {
        "affected_silicon_revisions": [
            str(r) for r in record.get("affected_silicon_revisions") or []
        ],
        "fixed_in_revision": None
        if record.get("fixed_in_revision") is None
        else str(record["fixed_in_revision"]),
        "title": record.get("title"),
        "workaround_status": workaround.get("status"),
        "steps": len(workaround.get("steps") or []),
    }


def records_by_file(data_dir: Path = DATA) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(data_dir.glob("*/*/errata-*.yaml")):
        doc = yaml.load(path.read_text(encoding="utf-8"), Loader=_loader())
        out[path.relative_to(data_dir.parent).as_posix()] = list(
            doc.get("records") or []
        )
    return out


def files_added_since(since: str, repo: Path = ROOT) -> set[str]:
    """Data files first added to git after ``since`` (any date git log accepts)."""
    out = subprocess.run(
        [
            "git",
            "log",
            f"--since={since}",
            "--diff-filter=A",
            "--name-only",
            "--format=",
            "--",
            "data/*/*/errata-*.yaml",
        ],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return {line.strip() for line in out.splitlines() if line.strip()}


def pick(
    files: dict[str, list[dict[str, Any]]],
    *,
    docs: int | None,
    per_doc: int,
    seed: int,
    only: set[str] | None = None,
    vendors: set[str] | None = None,
    families: list[str] | None = None,
    by_document: bool = False,
    total: int | None = None,
) -> list[dict[str, Any]]:
    """Draw ``docs`` documents (all when None), then records from each.

    A document is a data file, or with ``by_document`` one source document
    within a data file (a file can cite several revisions of an errata
    sheet). Each document gives ``per_doc`` records, or with ``total`` the
    documents share ``total`` records as evenly as their sizes allow: every
    document gets the same number where it has enough, and the remainder goes
    to documents drawn at random.
    """
    rng = random.Random(seed)
    names = sorted(
        f
        for f in files
        if (only is None or f in only)
        and (not vendors or f.split("/")[1] in vendors)
        and (not families or any(fnmatch.fnmatch(f.split("/")[2], g) for g in families))
        and files[f]
    )
    if docs is not None and docs < len(names):
        names = sorted(rng.sample(names, docs))
    groups: list[tuple[str, list[dict[str, Any]]]] = []
    for name in names:
        records = sorted(files[name], key=lambda r: r["id"])
        if by_document:
            docs_in_file: dict[str, list[dict[str, Any]]] = {}
            for r in records:
                key = str((r.get("source") or {}).get("document_id"))
                docs_in_file.setdefault(key, []).append(r)
            groups.extend((name, docs_in_file[k]) for k in sorted(docs_in_file))
        else:
            groups.append((name, records))
    if total is None:
        counts = [min(per_doc, len(g)) for _, g in groups]
    else:
        counts = _spread(total, [len(g) for _, g in groups], rng)
    entries = []
    for (name, records), count in zip(groups, counts):
        for record in sorted(rng.sample(records, count), key=lambda r: r["id"]):
            source = record.get("source") or {}
            entries.append(
                {
                    "record": record["id"],
                    "file": name,
                    "document_id": str(source.get("document_id")),
                    "document_revision": str(source.get("document_revision")),
                    "url": source.get("url"),
                    "where": record.get("vendor_ref") or source.get("section"),
                    "page": source.get("page"),
                    "reference_only": bool(record.get("reference_only")),
                    "checked": checked_fields(record),
                    "verdict": None,
                    "note": None,
                }
            )
    return entries


def _spread(total: int, sizes: list[int], rng: random.Random) -> list[int]:
    """Split ``total`` over groups of these sizes as evenly as possible."""
    total = min(total, sum(sizes))
    level = 0
    while sum(min(n, level + 1) for n in sizes) <= total:
        level += 1
    counts = [min(n, level) for n in sizes]
    open_ = [i for i, n in enumerate(sizes) if n > level]
    for i in rng.sample(open_, total - sum(counts)):
        counts[i] += 1
    return counts


def problems(
    report: dict[str, Any], files: dict[str, list[dict[str, Any]]]
) -> list[str]:
    """What is wrong with a report file (empty when it is consistent with the data)."""
    out: list[str] = []
    by_id = {r["id"]: r for records in files.values() for r in records}
    for k in ("checked_on", "seed", "entries"):
        if k not in report:
            out.append(f"missing {k!r}")
    for e in report.get("entries") or []:
        rid = e.get("record")
        record = by_id.get(rid)
        if record is None:
            # A record taken out of main after it was checked keeps its entry,
            # with ``removed`` saying where it went.
            if not e.get("removed"):
                out.append(f"{rid}: no such record")
            continue
        verdict = e.get("verdict")
        if verdict not in VERDICTS:
            out.append(f"{rid}: verdict must be one of {VERDICTS}, not {verdict!r}")
        if verdict == "mismatch" and not e.get("note"):
            out.append(f"{rid}: a mismatch needs a note saying what differs")
        if verdict == "unverifiable" and not e.get("note"):
            out.append(
                f"{rid}: an unverifiable entry needs a note saying what could not be confirmed"
            )
        if verdict == "match" and e.get("checked") != checked_fields(record):
            out.append(
                f"{rid}: the record changed after it was checked; check it again"
            )
    return out


EXCERPT_LINES = 60


def _source_tables():
    spec = importlib.util.spec_from_file_location(
        "source_tables", ROOT / "importers" / "source_tables.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["source_tables"] = module
    spec.loader.exec_module(module)
    return module


def excerpt(text: str, where: str, page: int | None) -> list[str]:
    """The lines of a PDF's layout text where the entry's section starts.

    A heading that starts with the section or erratum id and is not a contents
    line (no dot leaders) is taken; when several are, the first one followed
    by a description or workaround. With no such heading, the entry's page.
    """
    lines = text.splitlines()
    key = re.compile(rf"^\s*{re.escape(where)}(?![\w.])")
    found = [
        i for i, line in enumerate(lines) if key.match(line) and "....." not in line
    ]

    def body(i: int) -> bool:
        near = " ".join(lines[i : i + 12])
        return bool(re.search(r"Description|Workaround|Category|Function", near))

    start = next((i for i in reversed(found) if body(i)), found[-1] if found else None)
    number = re.search(r"\d{5,}", where)
    if start is None and number:
        start = next(
            (i for i, line in enumerate(lines) if number.group() in line and body(i)),
            None,
        )
    if start is not None:
        out = lines[start : start + EXCERPT_LINES]
    elif page:
        pages = text.split("\f")
        out = pages[page - 1].splitlines()[:EXCERPT_LINES] if page <= len(pages) else []
    else:
        out = []
    return [re.sub(r" {3,}", "  ", line.rstrip()) for line in out if line.strip()]


NORDIC_PAGE = re.compile(
    r"^https://docs\.nordicsemi\.com/r/bundle/errata_[a-z0-9_]+/page/err/[a-z0-9/_.-]+\.html$"
)


def _is_nordic_page(url: str) -> bool:
    return bool(NORDIC_PAGE.match(url))


class _TextOf(html.parser.HTMLParser):
    """The visible text of an HTML page, one block per line."""

    BLOCKS = {"p", "li", "h1", "h2", "h3", "h4", "tr", "div", "pre", "br", "td"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        if tag in ("script", "style", "nav", "header", "footer"):
            self.skip += 1
        if tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "header", "footer") and self.skip:
            self.skip -= 1
        if tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def nordic_page_text(url: str) -> list[str]:
    """The text of one Nordic anomaly page, from its first line about the anomaly."""
    if not _is_nordic_page(url):
        raise ValueError(f"not a Nordic errata page: {url}")
    with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 - fixed host
        page = resp.read().decode("utf-8", "replace")
    parser = _TextOf()
    parser.feed(page)
    lines = [
        re.sub(r"\s+", " ", line).strip() for line in "".join(parser.parts).splitlines()
    ]
    lines = [line for line in lines if line]
    start = next(
        (i for i, line in enumerate(lines) if line.startswith("This anomaly applies")),
        0,
    )
    return lines[max(0, start - 2) :]


def print_excerpts(reports: list[Path], pdf_dir: Path, fetch: bool) -> int:
    st = _source_tables()
    manifest = st.sources.load_manifest(ROOT / "sources")
    docs = {d["document_id"]: d for v in st.VENDORS for d in manifest.get(v, [])}
    for report_path in reports:
        report = yaml.load(report_path.read_text(encoding="utf-8"), Loader=_loader())
        for e in report.get("entries") or []:
            if e.get("verdict") is not None:
                continue
            c = e["checked"]
            print(
                f"=== {e['record']} | {e['document_id']} rev {e['document_revision']}"
            )
            print(
                f"record: {c['title']} | revs {' '.join(c['affected_silicon_revisions'])}"
                f" fixed {c['fixed_in_revision']} | workaround {c['workaround_status']},"
                f" {c['steps']} step(s)"
            )
            doc = docs.get(e["document_id"])
            if doc is None:
                url = str(e.get("url") or "")
                if _is_nordic_page(url):
                    if not fetch:
                        print("(a Nordic web page; run with --fetch to print it)")
                        continue
                    try:
                        lines = nordic_page_text(url)
                    except Exception as exc:  # noqa: BLE001 - report and go on
                        print(f"(could not read the page: {exc})")
                        continue
                    print("\n".join(lines[:EXCERPT_LINES * 2]) or "(empty page)")
                    continue
                print("(not an ST or TI PDF in sources/, or a Nordic page)")
                continue
            try:
                text = st.pdf_to_text(st.cached_pdf(doc, pdf_dir, fetch))
            except Exception as exc:  # noqa: BLE001 - report and go on
                print(f"(could not read the PDF: {exc})")
                continue
            lines = excerpt(text, str(e["where"]), e.get("page"))
            print("\n".join(lines) if lines else f"(section {e['where']} not found)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pick", help="write a new sample to check")
    p.add_argument(
        "--since", help="only documents whose data file was added after this date"
    )
    p.add_argument("--docs", type=int, help="how many documents (default: all)")
    p.add_argument("--per-doc", type=int, default=1)
    p.add_argument(
        "--by-document",
        action="store_true",
        help="treat each source document in a data file as its own document",
    )
    p.add_argument(
        "--total",
        type=int,
        help="share this many records evenly over the documents instead of --per-doc",
    )
    p.add_argument(
        "--vendor",
        action="append",
        help="only this manufacturer's data files (the folder under data/); repeatable",
    )
    p.add_argument(
        "--family",
        action="append",
        help="only data files in a family folder matching this pattern, such as"
        " 'msp430*'; repeatable",
    )
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--checked-on", help="date written into the report (default: unset)")
    p.add_argument("-o", "--out", required=True)
    s = sub.add_parser("summary", help="counts and mismatches of a report")
    s.add_argument("report")
    x = sub.add_parser(
        "excerpt", help="print each open entry's section from its ST or TI PDF"
    )
    x.add_argument("reports", nargs="+", type=Path)
    x.add_argument("--pdf-dir", type=Path, required=True)
    x.add_argument("--fetch", action="store_true", help="download missing PDFs")
    args = ap.parse_args(argv)
    if args.cmd == "excerpt":
        return print_excerpts(args.reports, args.pdf_dir, args.fetch)

    files = records_by_file()
    if args.cmd == "pick":
        only = files_added_since(args.since) if args.since else None
        entries = pick(
            files,
            docs=args.docs,
            per_doc=args.per_doc,
            seed=args.seed,
            only=only,
            vendors=set(args.vendor or []),
            families=args.family or None,
            by_document=args.by_document,
            total=args.total,
        )
        report = {
            "checked_on": args.checked_on,
            "seed": args.seed,
            "selection": {
                "since": args.since,
                "docs": args.docs,
                "per_doc": args.per_doc,
                "vendors": sorted(args.vendor or []) or None,
                **({"families": args.family} if args.family else {}),
                **({"by_document": True} if args.by_document else {}),
                **({"total": args.total} if args.total is not None else {}),
            },
            "entries": entries,
        }
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(
            yaml.safe_dump(report, sort_keys=False, allow_unicode=True, width=100),
            encoding="utf-8",
        )
        print(
            f"{len(entries)} record(s) from {len({e['file'] for e in entries})} document(s) -> {args.out}"
        )
        return 0

    report = yaml.load(Path(args.report).read_text(encoding="utf-8"), Loader=_loader())
    entries = report.get("entries") or []
    counts = {
        v: sum(1 for e in entries if e.get("verdict") == v) for v in (*VERDICTS, None)
    }
    print(
        f"{len(entries)} entries: {counts['match']} match, {counts['mismatch']} mismatch, "
        f"{counts['unverifiable']} unverifiable, {counts[None]} open"
    )
    for e in entries:
        if e.get("verdict") in ("mismatch", "unverifiable"):
            print(
                f"- {e['verdict']}: {e['record']} ({e['document_id']} rev {e['document_revision']}): {e.get('note')}"
            )
    found = problems(report, files)
    for line in found:
        print(f"problem: {line}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
