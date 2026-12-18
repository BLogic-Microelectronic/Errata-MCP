"""Audit MSP430 errata whose records share one text across many sheets.

The MSP430 importer wrote one text per erratum and reused it on every sheet
that lists the erratum. Where the sheets do not all say the same thing, some
records are wrong (CPU22, PMM11 and PMM12 were, fixed in #408). For every
erratum carried by at least --min-sheets MSP430 sheets this reads the
erratum's section from each sheet and prints:

- the wordings the sheets use, grouped, with the words in which each
  less common wording differs from the most common one;
- each record whose text has a number (or a token with a digit, such as a
  register name or a version) that its own sheet's section does not have.

It only prints leads; each one is checked against the sheet by hand before a
record changes.

    uv run python importers/ti/shared_text_audit.py --pdf-dir .cache/source-pdfs --fetch
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcu_errata_mcp.core import load_dataset  # noqa: E402
import section_variants  # noqa: E402
from section_variants import NOISE, _load  # noqa: E402

IDENT = re.compile(r"\b[a-z_][a-z0-9_]*\d[a-z0-9_]*\b")
NUMBER = re.compile(r"(?<![a-z0-9_.])v?(\d+(?:\.\d+)*)")
HEX = re.compile(r"\b0x[0-9a-f]+\b|\b[0-9][0-9a-f]*h\b")

MAX_LINES = 200
HEADING = re.compile(r"^\s*[A-Z][A-Z0-9]{1,9}\d+\s{2,}\S.*Module\s*$")


def section(text: str, ref: str) -> list[str]:
    """The erratum's detailed section, with its continuation pages.

    Unlike section_variants.section, a "REF (continued)" line neither starts
    nor ends the section, so a section that runs onto the next page is read
    from its first page and in full.
    """
    lines = text.splitlines()
    key = re.compile(rf"^\s*{re.escape(ref)}(?![\w.])")
    cont = re.compile(rf"^\s*{re.escape(ref)}\s*\(continued\)", re.I)
    found = [
        i for i, line in enumerate(lines)
        if key.match(line) and "....." not in line and not cont.match(line)
    ]

    def has_body(i: int) -> bool:
        return bool(re.search(r"Description|Workaround|Category|Function", " ".join(lines[i : i + 12])))

    start = next((i for i in reversed(found) if has_body(i)), None)
    if start is None:
        return []
    out = []
    for line in lines[start : start + MAX_LINES]:
        line = line.replace("\f", "")
        if cont.match(line):
            continue
        # a page that carries on the same erratum repeats its heading
        if out and HEADING.match(line) and not key.match(line):
            break
        if not line.strip() or NOISE.search(line):
            continue
        out.append(re.sub(r"\s{2,}", "  ", line.strip()))
    return out


def body(lines: list[str]) -> str:
    """The section from its Description on, lower-cased, line breaks joined."""
    start = next((i for i, x in enumerate(lines) if x.startswith("Description")), 0)
    text = "\n".join(lines[start:]).lower()
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # words split at a line end
    # page footers the section reader keeps on some sheets
    text = re.sub(r"submit documentation feedback", " ", text)
    text = re.sub(r"\n\d+ msp430\S* device erratasheet slaz\S+ .*", " ", text)
    return re.sub(r"\s+", " ", text)


def tokens(text: str) -> set[str]:
    """Tokens with a digit: numbers, versions, register and pin names."""
    text = text.lower()
    return set(IDENT.findall(text)) | set(NUMBER.findall(text)) | set(HEX.findall(text))


def record_text(r) -> str:
    w = r.workaround
    return " ".join(
        [r.title, r.description_summary, *r.trigger_conditions, w.summary or "", *(w.steps or [])]
    )


def word_diff(a: str, b: str, limit: int = 400) -> str:
    sa, sb = a.split(), b.split()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_opcodes():
        if op != "equal":
            out.append(f"[-{' '.join(sa[i1:i2])}-]{{+{' '.join(sb[j1:j2])}+}}")
    s = " ".join(out)
    return s if len(s) <= limit else s[:limit] + " ..."


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--pdf-dir", type=Path, default=ROOT / ".cache" / "source-pdfs")
    p.add_argument("--fetch", action="store_true", help="download missing PDFs")
    p.add_argument("--min-sheets", type=int, default=20)
    p.add_argument(
        "--full", action="store_true",
        help="for errata with several wordings, print each wording in full with the record texts of its sheets",
    )
    p.add_argument("refs", nargs="*", help="only these errata (default: all shared ones)")
    args = p.parse_args(argv)

    st = _load("source_tables", ROOT / "importers" / "source_tables.py")
    manifest = st.sources.load_manifest(ROOT / "sources")
    docs = {d["document_id"]: d for d in manifest.get("ti", [])}
    msp = [
        r for r in load_dataset().records
        if r.vendor == "ti" and r.family.startswith("msp430")
    ]
    per_ref: dict[str, list] = defaultdict(list)
    for r in msp:
        per_ref[r.vendor_ref].append(r)
    refs = args.refs or sorted(k for k, v in per_ref.items() if len(v) >= args.min_sheets)
    records = [r for k in refs for r in per_ref[k]]
    texts: dict[str, str] = {}
    for doc_id in sorted({r.source.document_id for r in records}):
        try:
            doc = docs.get(doc_id)
            if doc is None:
                raise ValueError("not in sources/")
            texts[doc_id] = st.pdf_to_text(st.cached_pdf(doc, args.pdf_dir, args.fetch))
        except Exception as exc:  # noqa: BLE001 - report and go on
            print(f"!! {doc_id}: could not read the PDF: {exc}")

    totals = Counter()
    for ref in refs:
        bodies: dict[str, str] = {}
        rtext: dict[str, str] = {}
        flags: list[str] = []
        missing: list[str] = []
        for r in sorted(per_ref[ref], key=lambda r: r.source.document_id):
            doc_id = r.source.document_id
            if doc_id not in texts:
                continue
            lines = section(texts[doc_id], ref)
            if not lines:
                missing.append(doc_id)
                continue
            bodies[doc_id] = body(lines)
            rtext[doc_id] = record_text(r)
            sheet = " ".join(lines)
            flat = re.sub(r"\s+", "", sheet.lower())
            extra = sorted(
                t for t in tokens(record_text(r)) - tokens(sheet)
                # single digits are mostly list numbers and core levels;
                # a name with a digit counts as found inside a longer one
                # (ADC12 in ADC12CTL0)
                if not (t.isdigit() and len(t) == 1) and not (t[0].isalpha() and t in flat)
            )
            if extra:
                flags.append(f"  record {r.id} ({doc_id}): not in sheet: {' '.join(extra)}")
        groups: dict[str, list[str]] = defaultdict(list)
        for doc_id, text in bodies.items():
            groups[text].append(doc_id)
        ordered = sorted(groups.items(), key=lambda kv: -len(kv[1]))
        totals["errata"] += 1
        totals["sheets"] += len(bodies)
        totals["flagged records"] += len(flags)
        totals["sections not found"] += len(missing)
        if len(ordered) > 1:
            totals["errata with several wordings"] += 1
        print(
            f"##### {ref}: {len(bodies)} sheets, {len(ordered)} wordings, "
            f"{len(flags)} records with tokens not in their sheet"
        )
        if ordered:
            print(f"  main wording ({len(ordered[0][1])} sheets): {ordered[0][0][:600]}")
        for text, members in ordered[1:]:
            print(f"  variant ({len(members)} sheets: {' '.join(members[:12])}{' ...' if len(members) > 12 else ''})")
            print(f"    {word_diff(ordered[0][0], text)}")
        if args.full and len(ordered) > 1:
            for n, (text, members) in enumerate(ordered):
                print(f"  -- wording {n} ({len(members)} sheets: {' '.join(members)})")
                print(f"     sheet: {text}")
                for rt, c in Counter(rtext[d] for d in members).most_common():
                    print(f"     record x{c}: {rt}")
        print("\n".join(flags[:40]))
        if len(flags) > 40:
            print(f"  ... {len(flags) - 40} more")
        if missing:
            print(f"  section not found: {' '.join(missing)}")
    print("##### totals: " + ", ".join(f"{k} {v}" for k, v in totals.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
