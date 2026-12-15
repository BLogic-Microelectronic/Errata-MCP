#!/usr/bin/env python3
"""Report on the Espressif data: unverified fields and source links.

Two checks on ``data/espressif/``, without touching the data:

* **Unverified fields.** For each chip, how many records list fields in
  ``unverified_fields`` and which fields they are, plus the revision map's own
  ``unverified_fields``. ``--format markdown`` prints the table used in this
  directory's README.
* **Source links.** Every ``source.url`` and ``source.archive_url``:

  - always: https, on the expected host and path; every ``archive_url`` names
    the same pinned esp-chip-errata commit;
  - with ``--source PATH`` (a checkout of esp-chip-errata that contains the
    pinned commit): the file each ``archive_url`` names exists at that commit,
    and an errata page ``url`` names the same file as its ``archive_url``;
  - with ``--online``: each distinct URL answers with HTTP 2xx or 3xx. This is
    the only check that needs the network, so it is off by default.

Usage (from the repository root)::

    uv run python importers/espressif/data_report.py
    uv run python importers/espressif/data_report.py --source /tmp/esp-chip-errata
    uv run python importers/espressif/data_report.py --online
    uv run python importers/espressif/data_report.py --format markdown

Exit status: 0 when every link check that ran passed, 1 when a link problem
was found, 2 on usage errors. Unverified fields never change the exit status;
they are reported so a person can confirm them.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "data"

DOCS_PREFIX = "https://docs.espressif.com/projects/esp-chip-errata/en/latest/"
ARCHIVE_RE = re.compile(
    r"^https://github\.com/espressif/esp-chip-errata/blob/"
    r"(?P<commit>[0-9a-f]{40})/(?P<path>docs/en/(?:[A-Za-z0-9_./-]|%[0-9A-F]{2})+\.rst)$"
)


@dataclass
class Link:
    file: str  # data file, relative to data/espressif ("esp32/revisions-esp32.yaml")
    owner: str  # record id, or "revision map"
    url: str | None
    archive_url: str | None


@dataclass
class ChipCount:
    family: str
    records: int = 0
    unverified_records: int = 0
    fields: Counter[str] = field(default_factory=Counter)
    map_fields: tuple[str, ...] = ()


# --------------------------------------------------------------------------- #
# Reading the data
# --------------------------------------------------------------------------- #


def _yaml_files(data_dir: Path) -> list[Path]:
    return sorted((data_dir / "espressif").glob("*/*.yaml"))


def read_data(data_dir: Path) -> tuple[dict[str, ChipCount], list[Link]]:
    """Counts per family and every source link, from the raw YAML files."""
    counts: dict[str, ChipCount] = {}
    links: list[Link] = []
    for path in _yaml_files(data_dir):
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        rel = path.relative_to(data_dir / "espressif").as_posix()
        family = path.parent.name
        count = counts.setdefault(family, ChipCount(family))
        if doc.get("kind") == "errata":
            for rec in doc.get("records") or []:
                count.records += 1
                unverified = rec.get("unverified_fields") or []
                if unverified:
                    count.unverified_records += 1
                    count.fields.update(unverified)
                src = rec.get("source") or {}
                links.append(
                    Link(rel, rec["id"], src.get("url"), src.get("archive_url"))
                )
        else:
            count.map_fields = tuple(doc.get("unverified_fields") or ())
            src = doc.get("source") or {}
            links.append(
                Link(rel, "revision map", src.get("url"), src.get("archive_url"))
            )
    return counts, links


# --------------------------------------------------------------------------- #
# Link checks
# --------------------------------------------------------------------------- #


def static_problems(links: list[Link]) -> list[str]:
    """Problems visible from the URLs alone."""
    problems = []
    commits = Counter()
    for link in links:
        where = f"{link.file}: {link.owner}"
        family = link.file.split("/", 1)[0]
        if not link.url:
            problems.append(f"{where}: no source.url")
        elif not link.url.startswith(f"{DOCS_PREFIX}{family}/"):
            problems.append(
                f"{where}: url is not under {DOCS_PREFIX}{family}/: {link.url}"
            )
        if not link.archive_url:
            problems.append(f"{where}: no source.archive_url")
            continue
        m = ARCHIVE_RE.match(link.archive_url)
        if not m:
            problems.append(
                f"{where}: archive_url is not a pinned esp-chip-errata .rst link: "
                f"{link.archive_url}"
            )
            continue
        commits[m["commit"]] += 1
    if len(commits) > 1:
        listed = ", ".join(f"{c[:12]} ({n})" for c, n in commits.most_common())
        problems.append(f"archive_url links name more than one commit: {listed}")
    return problems


def _git(source: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(source), *args], capture_output=True, text=True, check=False
    )


def page_rst(url: str, family: str) -> str | None:
    """The .rst an errata page URL is built from, or None for other pages.

    ``.../latest/esp32/03-errata-description/esp32/x.html`` comes from
    ``docs/en/03-errata-description/esp32/x.rst``. Index pages (chip
    identification, summary) are assembled from several files and are skipped.
    """
    rest = url.removeprefix(f"{DOCS_PREFIX}{family}/")
    if not rest.startswith("03-errata-description/") or not rest.endswith(".html"):
        return None
    return f"docs/en/{unquote(rest.removesuffix('.html'))}.rst"


def source_problems(links: list[Link], source: Path) -> list[str]:
    """Problems found by looking the archive files up in a checkout."""
    problems = []
    checked_commits: dict[str, bool] = {}
    for link in links:
        m = ARCHIVE_RE.match(link.archive_url or "")
        if not m:
            continue  # already reported by static_problems
        where = f"{link.file}: {link.owner}"
        commit, path = m["commit"], unquote(m["path"])
        if commit not in checked_commits:
            checked_commits[commit] = (
                _git(source, "cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
            )
            if not checked_commits[commit]:
                problems.append(
                    f"commit {commit[:12]} is not in {source}; fetch it "
                    "(a shallow clone of master may not contain it)"
                )
        if not checked_commits[commit]:
            continue
        if _git(source, "cat-file", "-e", f"{commit}:{path}").returncode != 0:
            problems.append(f"{where}: {path} does not exist at {commit[:12]}")
        family = link.file.split("/", 1)[0]
        expected = page_rst(link.url or "", family)
        if expected and expected != path:
            # Shared descriptions are published under the target's own folder.
            shared = path.replace(
                "/03-errata-description/shared/", f"/03-errata-description/{family}/"
            )
            if expected != shared:
                problems.append(
                    f"{where}: url names {expected} but archive_url names {path}"
                )
    return problems


def online_problems(links: list[Link], timeout: float = 20.0) -> list[str]:
    """Problems found by requesting each distinct URL."""
    problems = []
    urls = sorted({u for link in links for u in (link.url, link.archive_url) if u})
    for url in urls:
        status = fetch_status(url, timeout)
        if not isinstance(status, int) or status >= 400:
            problems.append(f"{url}: {status}")
    return problems


def fetch_status(url: str, timeout: float) -> int | str:
    """HTTP status of ``url`` (redirects followed), or the error text."""
    req = urllib.request.Request(
        url, method="HEAD", headers={"User-Agent": "mcu-errata-mcp-link-check"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return f"error: {getattr(exc, 'reason', exc)}"


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #


def _fields_text(fields: Counter[str]) -> str:
    return ", ".join(f"{name} ({n})" for name, n in sorted(fields.items())) or "none"


def unverified_table(counts: dict[str, ChipCount]) -> str:
    """Markdown table of unverified fields per chip family."""
    rows = [
        "| Family | Records | Records with unverified fields | Fields | Revision map |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    total = ChipCount("total")
    for family in sorted(counts):
        c = counts[family]
        rows.append(
            f"| {family} | {c.records} | {c.unverified_records} | "
            f"{_fields_text(c.fields)} | {', '.join(c.map_fields) or 'none'} |"
        )
        total.records += c.records
        total.unverified_records += c.unverified_records
        total.fields.update(c.fields)
    rows.append(
        f"| **all** | {total.records} | {total.unverified_records} | "
        f"{_fields_text(total.fields)} | |"
    )
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--source",
        type=Path,
        help="checkout of espressif/esp-chip-errata containing the pinned commit",
    )
    parser.add_argument(
        "--online", action="store_true", help="request every URL (needs network)"
    )
    parser.add_argument("--format", choices=("text", "markdown"), default="text")
    args = parser.parse_args(argv)

    if not (args.data_dir / "espressif").is_dir():
        print(f"error: no espressif/ under {args.data_dir}", file=sys.stderr)
        return 2
    if args.source is not None and not (args.source / ".git").exists():
        print(f"error: {args.source} is not a git checkout", file=sys.stderr)
        return 2

    counts, links = read_data(args.data_dir)
    if args.format == "markdown":
        print(unverified_table(counts))
        return 0

    print("Unverified fields")
    for family in sorted(counts):
        c = counts[family]
        print(
            f"  {family}: {c.unverified_records} of {c.records} records; "
            f"fields: {_fields_text(c.fields)}; "
            f"revision map: {', '.join(c.map_fields) or 'none'}"
        )

    problems = static_problems(links)
    checks = ["static"]
    if args.source is not None:
        problems += source_problems(links, args.source)
        checks.append("source checkout")
    if args.online:
        problems += online_problems(links)
        checks.append("online")
    print(f"Source links: {len(links)} records and maps; checks: {', '.join(checks)}")
    for p in problems:
        print(f"  PROBLEM {p}")
    if not problems:
        print("  all passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
