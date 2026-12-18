"""Print every distinct wording of one erratum across the TI sheets that list it.

Many MSP430 errata (CPU22, PMM11, PMM12 and others) appear in hundreds of
sheets. The importer wrote one text per erratum, but the sheets do not all say
the same thing: thresholds, cycle counts and compiler tables differ. This
reads the erratum's section from every sheet that has a record for it, groups
the sheets by the section's wording, and prints each wording once with the
sheets that carry it, so the records can be checked against their own sheet.

    uv run python importers/ti/section_variants.py --pdf-dir .cache/source-pdfs \\
        --fetch CPU22 PMM11 PMM12

PDFs are taken from the cache or, with --fetch, downloaded from the URL in
sources/ and kept only when their SHA-256 is the recorded one.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from mcu_errata_mcp.core import load_dataset  # noqa: E402

MAX_LINES = 70

# Running page headers and footers in TI errata sheets.
NOISE = re.compile(
    r"Copyright|Submit Document Feedback|www\.ti\.com|Errata$|Advisory Descriptions"
    r"|^\s*\d+\s*$|^\s*SLAZ\d+"
    # page footer: "16  MSP430F6720 Microcontroller  SLAZ338AF – OCTOBER 2012 – ..."
    r"|\bSLAZ\d+[A-Z]*\s+[–-]\s+[A-Z]+ \d{4}"
)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def section(text: str, ref: str) -> list[str]:
    """The lines of the erratum's detailed section, headers and footers removed.

    The section starts at the last heading line that begins with the erratum id
    and is followed by a description, and ends before the next erratum heading
    (an id followed by a module name) or after MAX_LINES lines.
    """
    lines = text.splitlines()
    key = re.compile(rf"^\s*{re.escape(ref)}(?![\w.])")
    found = [i for i, line in enumerate(lines) if key.match(line) and "....." not in line]

    def body(i: int) -> bool:
        return bool(re.search(r"Description|Workaround|Category|Function", " ".join(lines[i : i + 12])))

    start = next((i for i in reversed(found) if body(i)), None)
    if start is None:
        return []
    heading = re.compile(r"^\s*[A-Z][A-Z0-9]{1,9}\d+\s{2,}\S.*Module\s*$")
    out = []
    for line in lines[start : start + MAX_LINES]:
        line = line.replace("\f", "")
        if out and heading.match(line):
            break
        if not line.strip() or NOISE.search(line):
            continue
        out.append(re.sub(r"\s{2,}", "  ", line.strip()))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("refs", nargs="+", help="erratum ids, e.g. CPU22")
    p.add_argument("--pdf-dir", type=Path, default=ROOT / ".cache" / "source-pdfs")
    p.add_argument("--fetch", action="store_true", help="download missing PDFs")
    args = p.parse_args(argv)

    st = _load("source_tables", ROOT / "importers" / "source_tables.py")
    manifest = st.sources.load_manifest(ROOT / "sources")
    docs = {d["document_id"]: d for d in manifest.get("ti", [])}
    records = [r for r in load_dataset().records if r.vendor == "ti" and r.vendor_ref in args.refs]
    texts: dict[str, str] = {}
    for doc_id in sorted({r.source.document_id for r in records}):
        doc = docs.get(doc_id)
        try:
            if doc is None:
                raise ValueError("not in sources/")
            texts[doc_id] = st.pdf_to_text(st.cached_pdf(doc, args.pdf_dir, args.fetch))
        except Exception as exc:  # noqa: BLE001 - report and go on
            print(f"!! {doc_id}: could not read the PDF: {exc}")
    for ref in args.refs:
        groups: dict[str, list[str]] = defaultdict(list)
        bodies: dict[str, list[str]] = {}
        for r in sorted((r for r in records if r.vendor_ref == ref), key=lambda r: r.source.document_id):
            text = texts.get(r.source.document_id)
            if text is None:
                continue
            lines = section(text, ref)
            # Group on the description and workaround: the Category line and
            # the heading's layout vary between sheets without changing them.
            desc = next((i for i, x in enumerate(lines) if x.startswith("Description")), 0)
            norm = re.sub(r"\s+", " ", " ".join(lines[desc:]))
            key = hashlib.sha256(norm.encode()).hexdigest()[:10] if lines else "not-found"
            groups[key].append(f"{r.source.document_id}:{r.id}")
            bodies[key] = lines
        print(f"##### {ref}: {sum(map(len, groups.values()))} sheets, {len(groups)} wordings")
        for key, members in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            print(f"=== {ref} wording {key}: {len(members)} sheets")
            print("sheets: " + " ".join(m.split(":")[0] for m in members))
            print("\n".join(bodies[key]) or "(section not found)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
