"""Data report for CI: source-link checks and the count of unverified fields.

Run over one or more data directories (default: the bundled ``data/``)::

    mcu-errata-mcp-report                      # text report
    mcu-errata-mcp-report --format markdown    # for a GitHub job summary
    mcu-errata-mcp-report --online             # also fetch every distinct URL

Link checks, all offline unless ``--online`` is given:

* every ``source.url`` and ``source.archive_url`` (records and revision maps)
  is an https URL with a host name, no user name or password and no spaces;
* the records citing one document (``source.document_id``) all cite the same
  ``document_revision`` and ``date``, so a partly updated import is caught;
* the records citing one document link to one host (and one archive host);
* every link points to a host the vendor publishes its documents on
  (``SOURCE_HOSTS``): ``www.st.com`` for ST, ``www.ti.com`` for TI, and so on;
* with ``--online``: each distinct URL answers with HTTP 2xx or 3xx. HTTP 401,
  403 and 429 (a site refusing automated clients) are listed as not checked
  and do not fail the run. So is a URL whose document ``sources/<vendor>.yaml``
  (next to the data directory) marks with ``not_available_since``: the vendor
  no longer serves it, and the records keep citing the revision they were
  written from.

The unverified count lists, per chip group, how many records name fields in
``unverified_fields`` and which, and the revision map's own unverified fields.
It never changes the exit status: it is there for a person to confirm.

Exit status: 0 when no link problem was found, 1 when one was, 2 on usage
errors (a directory that does not exist, data that does not load).
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from .errors import DataValidationError
from .loader import ErrataDataset, default_data_dir, load_dataset
from .models import SourceRef

USER_AGENT = (
    "mcu-errata-mcp-report (+https://github.com/BLogic-Microelectronic/mcu-errata-mcp)"
)


# Where each vendor's source documents may be linked from: vendor ->
# {"url" | "archive_url": ((host, path prefix), ...)}. A link must be on one of
# the listed hosts and start with the path prefix; a vendor or link kind not
# listed here is a problem. "acme" is the fake vendor of tests/fixtures/data,
# whose links use the reserved example.com domain (RFC 2606).
SOURCE_HOSTS: dict[str, dict[str, tuple[tuple[str, str], ...]]] = {
    "st": {"url": (("www.st.com", "/"),)},
    "ti": {"url": (("www.ti.com", "/"),)},
    "nordic": {"url": (("docs.nordicsemi.com", "/"),)},
    # NXP serves some sheets only to a signed-in account, from /webapp/Download.
    "nxp": {"url": (("www.nxp.com", "/docs/"), ("www.nxp.com", "/webapp/Download"))},
    "raspberrypi": {"url": (("pip.raspberrypi.com", "/documents/"),)},
    "espressif": {
        "url": (("docs.espressif.com", "/projects/esp-chip-errata/"),),
        "archive_url": (("github.com", "/espressif/esp-chip-errata/"),),
    },
    "acme": {
        "url": (("example.com", "/"),),
        "archive_url": (("example.com", "/"),),
    },
}


@dataclass(frozen=True)
class LinkProblem:
    owner: str  # record id, or "revision map <chip key>"
    message: str


@dataclass
class GroupCount:
    """Unverified fields in one chip group."""

    key: str
    records: int = 0
    unverified_records: int = 0
    fields: Counter[str] = field(default_factory=Counter)
    map_fields: tuple[str, ...] = ()


def _sources(ds: ErrataDataset) -> list[tuple[str, str, SourceRef]]:
    """(owner, vendor, source) for every record and revision map."""
    out = [(r.id, r.vendor, r.source) for r in ds.records]
    for chip in ds.chips():
        out.append((f"revision map {chip.key}", chip.vendor, chip.revision_map.source))
    return out


def host_problem(vendor: str, name: str, url: str) -> str | None:
    """Why ``url`` (source.``name``) is not on a host ``vendor`` publishes on, or None."""
    allowed = SOURCE_HOSTS.get(vendor, {}).get(name)
    if not allowed:
        return f"is not allowed: no {name} hosts are listed for vendor {vendor!r}"
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if any(host == h and parts.path.startswith(p) for h, p in allowed):
        return None
    listed = ", ".join(f"{h}{p}" for h, p in allowed)
    return f"is not on a {vendor} source host ({listed})"


def url_problem(url: str) -> str | None:
    """Why ``url`` is not a usable https link, or None."""
    if any(c.isspace() for c in url):
        return "contains white space"
    parts = urlsplit(url)
    if parts.scheme != "https":
        return "is not https"
    if not parts.hostname or "." not in parts.hostname:
        return "has no host name"
    if parts.username is not None or parts.password is not None:
        return "contains a user name or password"
    return None


def check_links(ds: ErrataDataset) -> list[LinkProblem]:
    """The offline link checks described in the module docstring."""
    problems: list[LinkProblem] = []
    for owner, vendor, src in _sources(ds):
        for name, url in (("url", src.url), ("archive_url", src.archive_url)):
            if url is None:
                continue
            why = url_problem(url) or host_problem(vendor, name, url)
            if why:
                problems.append(LinkProblem(owner, f"source.{name} {url!r} {why}"))

    by_doc: dict[str, list[tuple[str, SourceRef]]] = defaultdict(list)
    for r in ds.records:
        by_doc[r.source.document_id].append((r.id, r.source))
    for doc, cited in sorted(by_doc.items()):
        editions = Counter((s.document_revision, s.date) for _, s in cited)
        if len(editions) > 1:
            listed = ", ".join(
                f"rev {rev} ({date}): {n}"
                for (rev, date), n in sorted(
                    editions.items(), key=lambda e: (e[0][0], str(e[0][1] or ""))
                )
            )
            problems.append(
                LinkProblem(
                    doc, f"records cite more than one edition of {doc}: {listed}"
                )
            )
        for name in ("url", "archive_url"):
            hosts = Counter(
                urlsplit(u).hostname
                for _, s in cited
                if (u := getattr(s, name)) is not None
            )
            if len(hosts) > 1:
                listed = ", ".join(
                    f"{h}: {n}" for h, n in sorted(hosts.items(), key=str)
                )
                problems.append(
                    LinkProblem(
                        doc,
                        f"records citing {doc} link source.{name} to several hosts: {listed}",
                    )
                )
    return problems


# Answers that mean the site turned an automated client away (bot protection,
# rate limits), not that the document is gone. Some vendor sites answer GitHub's
# runners this way; such a URL is listed as not checked instead of failing.
REFUSED_STATUSES = frozenset({401, 403, 429})


def check_online(
    urls: Iterable[str],
    timeout: float = 20.0,
    refused: list[str] | None = None,
) -> list[LinkProblem]:
    """Fetch each distinct URL once; a problem for anything but HTTP 2xx/3xx.

    When ``refused`` is a list, URLs answered with a status in
    REFUSED_STATUSES are appended to it instead of being reported as problems.
    """
    problems: list[LinkProblem] = []
    for url in sorted(set(urls)):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.status
        except urllib.error.HTTPError as exc:
            status = exc.code
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            problems.append(LinkProblem(url, f"could not be fetched: {exc}"))
            continue
        if refused is not None and status in REFUSED_STATUSES:
            refused.append(f"{url} (HTTP {status})")
        elif not 200 <= status < 400:
            problems.append(LinkProblem(url, f"answered HTTP {status}"))
    return problems



def not_available_urls(data_dir: Path) -> dict[str, str]:
    """URLs that ``sources/*.yaml`` beside ``data_dir`` marks ``not_available_since``.

    Maps each URL to that day. Empty when there is no ``sources/`` directory
    (for example the data bundled in an installed package).
    """
    out: dict[str, str] = {}
    for file in sorted((data_dir.parent / "sources").glob("*.yaml")):
        doc = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
        for e in doc.get("documents") or []:
            if e.get("not_available_since") and e.get("url"):
                out[e["url"]] = str(e["not_available_since"])
    return out


def unverified_counts(ds: ErrataDataset) -> list[GroupCount]:
    out: list[GroupCount] = []
    for chip in ds.chips():
        g = GroupCount(chip.key, map_fields=tuple(chip.revision_map.unverified_fields))
        for r in ds.records_for_chip(chip):
            g.records += 1
            if r.unverified_fields:
                g.unverified_records += 1
                g.fields.update(r.unverified_fields)
        out.append(g)
    return out


def _fields_text(g: GroupCount) -> str:
    return ", ".join(f"{f} ({n})" for f, n in sorted(g.fields.items())) or "none"


def render_text(
    name: str, groups: list[GroupCount], problems: list[LinkProblem]
) -> str:
    lines = [f"{name}:"]
    for g in groups:
        lines.append(
            f"  {g.key}: {g.unverified_records} of {g.records} records with unverified fields "
            f"[{_fields_text(g)}]; revision map unverified: {', '.join(g.map_fields) or 'none'}"
        )
    total = sum(g.records for g in groups)
    unv = sum(g.unverified_records for g in groups)
    lines.append(f"  total: {unv} of {total} records with unverified fields")
    if problems:
        lines.append(f"  link problems ({len(problems)}):")
        lines.extend(f"    {p.owner}: {p.message}" for p in problems)
    else:
        lines.append("  link checks: OK")
    return "\n".join(lines)


def render_markdown(
    name: str, groups: list[GroupCount], problems: list[LinkProblem]
) -> str:
    total = sum(g.records for g in groups)
    unv = sum(g.unverified_records for g in groups)
    lines = [
        f"### mcu-errata-mcp data report: `{name}`",
        "",
        f"{unv} of {total} records have fields marked unverified.",
        "",
        "| Chip group | Records | With unverified fields | Fields | Revision map unverified |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for g in groups:
        lines.append(
            f"| `{g.key}` | {g.records} | {g.unverified_records} | {_fields_text(g)} | "
            f"{', '.join(g.map_fields) or 'none'} |"
        )
    lines.append("")
    if problems:
        lines.append(f"**Link problems ({len(problems)}):**")
        lines.append("")
        lines.extend(f"- `{p.owner}`: {p.message}" for p in problems)
    else:
        lines.append("Link checks: OK.")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcu-errata-mcp-report",
        description="Check source links and count unverified fields in mcu-errata-mcp data.",
    )
    parser.add_argument(
        "dirs", nargs="*", type=Path, help="data directories (default: bundled data/)"
    )
    parser.add_argument("--format", choices=("text", "markdown"), default="text")
    parser.add_argument(
        "--online",
        action="store_true",
        help="also fetch every distinct URL (needs the network)",
    )
    args = parser.parse_args(argv)

    dirs: list[Path] = args.dirs or [default_data_dir()]
    missing = [d for d in dirs if not d.is_dir()]
    if missing:
        parser.error(f"not a directory: {', '.join(map(str, missing))}")

    failed = False
    for d in dirs:
        try:
            ds = load_dataset(d)
        except DataValidationError as exc:
            print(
                f"{d}: data does not load ({len(exc.problems)} problem(s)); run mcu-errata-mcp-validate",
                file=sys.stderr,
            )
            return 2
        problems = check_links(ds)
        refused: list[str] = []
        if args.online:
            gone = not_available_urls(d)
            urls = [u for _, _, s in _sources(ds) for u in (s.url, s.archive_url) if u]
            skipped = sorted({u for u in urls if u in gone})
            urls = [u for u in urls if u not in gone]
            problems += check_online(urls, refused=refused)
        render = render_markdown if args.format == "markdown" else render_text
        print(render(str(d), unverified_counts(ds), problems))
        if refused:
            bullet = "- " if args.format == "markdown" else "  "
            print(
                f"\nNot checked: {len(refused)} URL(s) refused automated access "
                "(the site blocks bots or rate-limits; open them in a browser):"
            )
            print("\n".join(f"{bullet}{u}" for u in refused))
        if args.online and skipped:
            bullet = "- " if args.format == "markdown" else "  "
            print(
                f"\nNot checked: {len(skipped)} URL(s) the vendor no longer serves "
                "(sources/ marks them not_available_since; the records cite that revision):"
            )
            print("\n".join(f"{bullet}{u} (since {gone[u]})" for u in skipped))
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
