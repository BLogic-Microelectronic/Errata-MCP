"""Random sample checks: pick records per source document for a person or agent to
compare with the document, and keep the verdicts in the repository.

The CI cross-check compares affected revisions and workaround status with each
document's summary table. It does not read the prose: titles, summaries,
trigger conditions, steps and revision maps can still be wrong. A sample check
reads a few records of a document against the document itself.

    # pick 4 records from each of 15 random ST data files
    uv run python importers/sample_check.py pick --vendor st --docs 15 \\
        --per-doc 4 --seed 20261216 -o reports/sample-checks/2026-12-15-st.yaml

    # pick one record from each of 12 documents added since 2026-12-14
    uv run python importers/sample_check.py pick --since 2026-12-14 \\
        --docs 12 --per-doc 1 --seed 20261215 -o reports/sample-checks/2026-12-15.yaml

    # after filling in each entry's verdict (match or mismatch) and note
    uv run python importers/sample_check.py summary reports/sample-checks/2026-12-15.yaml

The pick is reproducible: the same data, options and seed give the same
entries. tests/core/test_sample_checks.py checks every report file: the
records still exist, every verdict is filled in correctly, and a record
checked as a match still has the values that were checked.
"""

from __future__ import annotations

import argparse
import random
import subprocess
import sys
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
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    names = sorted(
        f
        for f in files
        if (only is None or f in only)
        and (not vendors or f.split("/")[1] in vendors)
        and files[f]
    )
    if docs is not None and docs < len(names):
        names = sorted(rng.sample(names, docs))
    entries = []
    for name in names:
        records = sorted(files[name], key=lambda r: r["id"])
        for record in sorted(
            rng.sample(records, min(per_doc, len(records))), key=lambda r: r["id"]
        ):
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
        "--vendor",
        action="append",
        help="only this manufacturer's data files (the folder under data/); repeatable",
    )
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--checked-on", help="date written into the report (default: unset)")
    p.add_argument("-o", "--out", required=True)
    s = sub.add_parser("summary", help="counts and mismatches of a report")
    s.add_argument("report")
    args = ap.parse_args(argv)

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
        )
        report = {
            "checked_on": args.checked_on,
            "seed": args.seed,
            "selection": {
                "since": args.since,
                "docs": args.docs,
                "per_doc": args.per_doc,
                "vendors": sorted(args.vendor or []) or None,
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
