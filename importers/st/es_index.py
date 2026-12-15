"""Index an ST errata sheet (ESxxxx) to help write mcu-errata-mcp records.

This tool never writes finished records. It reads the text of an errata sheet
and prints what a person needs to write records by hand: the document revision
and date, and every erratum heading with its section number, grouped by
peripheral. With --skeleton it also prints a YAML skeleton per erratum, with
the source fields filled in and every text field left as a TODO that fails
validation, so an unfinished skeleton cannot be committed by mistake.

Input is the PDF (converted with poppler's ``pdftotext -layout``) or a text
file already produced that way.

    python importers/st/es_index.py es0182.pdf
    python importers/st/es_index.py es0182.txt --skeleton --url https://www.st.com/...
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

MONTHS = {
    m: i
    for i, m in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1
    )
}

# "ES0182 - Rev 19 - July 2026"
_COVER_RE = re.compile(r"\b(ES\d{3,4})\s*-\s*Rev\s+(\d+)\s*-\s*([A-Z][a-z]+)\s+(\d{4})\b")
# Revision history row: "17-Jul-2026   19   Added ..."
_HISTORY_RE = re.compile(r"^\s*(\d{1,2})-([A-Z][a-z]{2})-(\d{4})\s+(\d+)\b", re.M)
# Peripheral heading "2.13   bxCAN" and erratum heading "2.13.1   Title ..."
_HEADING_RE = re.compile(r"^\s*(2\.(\d+)(?:\.(\d+))?)\s{1,}(\S.*?)\s*$", re.M)
# Table-of-contents lines end in dot leaders and a page number; skip them.
_TOC_RE = re.compile(r"\.{4,}\s*\d+\s*$")

# ST heading text -> canonical name in schema/peripherals.yaml.
PERIPHERAL_NAMES = {
    "core": "core",
    "system": "system",
    "fsmc": "fsmc",
    "fmc": "fsmc",
    "sdio": "sdio",
    "adc": "adc",
    "dac": "dac",
    "tim": "timer",
    "iwdg": "watchdog",
    "wwdg": "watchdog",
    "rtc": "rtc",
    "i2c": "i2c",
    "usart": "usart",
    "spi/i2s": "spi",
    "spi": "spi",
    "i2s": "i2s",
    "bxcan": "can",
    "otg_fs": "usb_otg_fs",
    "otg_hs": "usb_otg_hs",
    "eth": "ethernet",
    "dma": "dma",
    "gpio": "gpio",
    "flash": "flash",
    "pwr": "power",
    "rcc": "clock",
    "dcmi": "dcmi",
    "rng": "rng",
    "crc": "crc",
    "cryp": "crypto",
    "hash": "crypto",
}


@dataclass
class Erratum:
    section: str
    title: str
    peripheral_heading: str
    peripheral: str | None  # canonical name, None if unknown


@dataclass
class EsIndex:
    document_id: str | None = None
    document_revision: str | None = None
    cover_month: str | None = None
    date: str | None = None  # YYYY-MM-DD from the revision history, if found
    errata: list[Erratum] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def pdf_to_text(path: Path) -> str:
    """Text of a PDF via ``pdftotext -layout`` (poppler-utils)."""
    try:
        out = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"], check=True, capture_output=True, text=True
        )
    except FileNotFoundError as exc:
        raise SystemExit("pdftotext not found; install poppler-utils") from exc
    return out.stdout


def index_text(text: str) -> EsIndex:
    idx = EsIndex()
    m = _COVER_RE.search(text)
    if m:
        idx.document_id, idx.document_revision = m.group(1), m.group(2)
        idx.cover_month = f"{m.group(3)} {m.group(4)}"
    else:
        idx.warnings.append("cover line 'ESxxxx - Rev N - Month YYYY' not found")

    if idx.document_revision:
        for d, mon, y, rev in _HISTORY_RE.findall(text):
            if rev == idx.document_revision and mon in MONTHS:
                idx.date = f"{y}-{MONTHS[mon]:02d}-{int(d):02d}"
        if idx.date is None:
            idx.warnings.append(
                f"revision history row for Rev {idx.document_revision} not found; set the date by hand"
            )

    headings: dict[str, str] = {}
    seen: set[str] = set()
    for m in _HEADING_RE.finditer(text):
        number, minor, sub, title = m.group(1), m.group(2), m.group(3), m.group(4)
        if _TOC_RE.search(m.group(0)):
            continue
        if sub is None:
            headings.setdefault(minor, title)
            continue
        if number in seen:
            continue  # running headers or repeated summary rows
        seen.add(number)
        heading = headings.get(minor, "")
        canon = PERIPHERAL_NAMES.get(heading.strip().lower())
        if canon is None:
            idx.warnings.append(f"{number}: no peripheral name for heading {heading!r}")
        idx.errata.append(Erratum(number, title, heading, canon))

    idx.errata.sort(key=lambda e: tuple(int(p) for p in e.section.split(".")))
    if not idx.errata:
        idx.warnings.append("no erratum headings (2.x.y) found")
    return idx


def _slug(title: str) -> str:
    words = re.findall(r"[a-z0-9]+", title.lower())
    return "-".join(words[:6]) or "todo"


def skeleton(idx: EsIndex, *, vendor: str, family: str, url: str) -> str:
    """YAML skeleton for each erratum. TODO fields fail validation on purpose."""
    lines = [
        "# DRAFT generated by importers/st/es_index.py. Every TODO must be replaced",
        "# by a person who has read the section in the document. Write summaries in",
        "# your own words; never copy the document's text.",
        'schema_version: "0.2"',
        "kind: errata",
        "records:",
    ]
    for e in idx.errata:
        periph = e.peripheral or "TODO"
        lines += [
            f"  - id: {vendor}-{family}-{periph.replace('_', '')}-{_slug(e.title)}",
            f"    vendor: {vendor}",
            f"    family: {family}",
            "    part_numbers: [TODO]",
            "    affected_silicon_revisions: [TODO]",
            "    fixed_in_revision: TODO",
            f"    peripheral: {periph}",
            f"    title: TODO  # heading in the document: {e.title}",
            "    description_summary: TODO",
            "    trigger_conditions: [TODO]",
            "    workaround: {status: TODO}",
            "    detectability: TODO",
            "    source:",
            f"      document_id: {idx.document_id or 'TODO'}",
            f'      document_revision: "{idx.document_revision or "TODO"}"',
            f"      date: {idx.date or 'TODO'}",
            f"      url: {url}",
            f'      section: "{e.section}"',
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", type=Path, help="errata sheet PDF, or text from pdftotext -layout")
    ap.add_argument("--skeleton", action="store_true", help="print a YAML skeleton instead of JSON")
    ap.add_argument("--vendor", default="st")
    ap.add_argument("--family", default="stm32f4")
    ap.add_argument("--url", default="TODO", help="https link to the document on st.com")
    args = ap.parse_args(argv)

    text = pdf_to_text(args.input) if args.input.suffix.lower() == ".pdf" else args.input.read_text()
    idx = index_text(text)
    for w in idx.warnings:
        print(f"warning: {w}", file=sys.stderr)
    if args.skeleton:
        sys.stdout.write(skeleton(idx, vendor=args.vendor, family=args.family, url=args.url))
    else:
        json.dump(asdict(idx), sys.stdout, indent=2)
        sys.stdout.write("\n")
    return 0 if idx.errata else 1


if __name__ == "__main__":
    raise SystemExit(main())
