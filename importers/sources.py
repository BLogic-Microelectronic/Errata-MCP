#!/usr/bin/env python3
"""The source manifest: every vendor document that data/ cites, in one list.

``sources/<vendor>.yaml`` lists each cited document once with its revision,
date and link, and how the document can be checked byte for byte:

* ``kind: pdf`` (ST, TI): the cited URL serves one PDF file. ``sha256`` is the
  SHA-256 of that file and ``sha256_checked`` the day it was taken; both stay
  ``null`` until a run of ``--fetch`` records them.
* ``kind: git`` (Espressif): the document is built from a git repository;
  ``commit`` is the commit the data was imported from.
* ``printed_as`` (optional, pdf only): the name a PDF prints for itself where
  it never prints ``document_id``, for the identity check of ``--fetch``.
* ``account_required`` (optional, pdf only): ``true`` when the vendor serves
  the file only to a signed-in account. ``--fetch`` cannot download it, so it
  lists the entry as not fetched instead of failing; a person compares a
  signed-in download with ``sha256``.
* ``not_available_since`` (optional): the day the vendor was found to no
  longer serve this revision at the cited URL (the file is gone, or replaced
  by a newer document that needs a vendor account). The records keep citing
  the revision they were written from; ``--fetch`` lists the entry as not
  fetched, and ``errata-guard-report --online`` lists the URL as not checked,
  instead of failing.
* ``kind: web`` (Nordic): the document is a set of web pages with no single
  file to hash; the revision and date are what can be compared.

Commands::

    python importers/sources.py --check            # offline: manifest matches data/
    python importers/sources.py --fetch            # download each pdf, compare sha256
    python importers/sources.py --fetch --write    # also record missing sha256 values

``--check`` runs in CI on every pull request: every document cited in data/
must be in the manifest with the same revision, date and URL, and every
manifest entry must be cited. ``--fetch`` needs the network; the weekly
"Source files check" workflow runs it. A file whose SHA-256 differs from the
recorded one means the vendor changed the file under the same link: a person
reads it and updates the records and the manifest.

Exit status: 0 when all is consistent, 1 when something differs, 2 when a file
could not be fetched or the manifest could not be read.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, NamedTuple

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
SOURCES_DIR = REPO_ROOT / "sources"
USER_AGENT = (
    "errata-guard-sources (+https://github.com/BLogic-Microelectronic/mcu-errata-mcp)"
)
KINDS = {"pdf", "git", "web"}
_FIELDS = ("document_id", "document_revision", "date", "url")


class Cited(NamedTuple):
    vendor: str
    document_id: str
    document_revision: str
    date: str
    url: str


def _load(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return yaml.load(f, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


_DATA_DOCS: dict[tuple[str, int, int], Any] = {}


def _load_data(path: Path) -> Any:
    """A data file, parsed once per run while it is unchanged.

    ``cited_documents`` and ``archive_commits`` both read every data file, and
    ``check`` calls both; the result is only read, never changed.
    """
    st = path.stat()
    key = (str(path.resolve()), st.st_mtime_ns, st.st_size)
    if key not in _DATA_DOCS:
        _DATA_DOCS[key] = _load(path)
    return _DATA_DOCS[key]


def document_url(vendor: str, url: str) -> str:
    """The URL that names a whole document.

    ST and TI records link to the PDF itself. Nordic and Espressif records link
    to one page of the document; the manifest keeps the document's root:
    everything before ``/03-errata-description/`` or ``/01-chip-identification/``
    (Espressif) and the bundle page without the anomaly's file name (Nordic).
    """
    if vendor == "espressif":
        for marker in ("/03-errata-description/", "/01-chip-identification/"):
            if marker in url:
                return url.split(marker)[0] + "/index.html"
        return url
    if vendor == "nordic":
        return url.rsplit("/", 1)[0] if url.endswith(".html") else url
    return url


def cited_documents(data_dir: Path = DATA_DIR) -> dict[tuple[str, str], set[Cited]]:
    """(vendor, document_id) -> every distinct citation of it in data/."""
    out: dict[tuple[str, str], set[Cited]] = {}
    for file in sorted(data_dir.glob("*/*/*.yaml")):
        doc = _load_data(file)
        records = doc.get("records", []) if doc.get("kind") == "errata" else [doc]
        for r in records:
            for s in (r["source"], r.get("id_value_source")):
                if not s:
                    continue
                c = Cited(
                    vendor=r["vendor"],
                    document_id=str(s["document_id"]),
                    document_revision=str(s["document_revision"]),
                    date=str(s["date"]),
                    url=document_url(r["vendor"], str(s["url"])),
                )
                out.setdefault((c.vendor, c.document_id), set()).add(c)
    return out


def archive_commits(data_dir: Path = DATA_DIR) -> dict[tuple[str, str], set[str]]:
    """(vendor, document_id) -> the git commits that records' archive_url pin."""
    out: dict[tuple[str, str], set[str]] = {}
    for file in sorted(data_dir.glob("*/*/*.yaml")):
        doc = _load_data(file)
        for r in doc.get("records", []) if doc.get("kind") == "errata" else []:
            url = str(r["source"].get("archive_url") or "")
            if url.startswith("https://github.com/") and "/blob/" in url:
                commit = url.split("/blob/", 1)[1].split("/", 1)[0]
                key = (r["vendor"], str(r["source"]["document_id"]))
                out.setdefault(key, set()).add(commit)
    return out


def load_manifest(sources_dir: Path = SOURCES_DIR) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for file in sorted(sources_dir.glob("*.yaml")):
        doc = _load(file) or {}
        out[file.stem] = list(doc.get("documents") or [])
    return out


def check(data_dir: Path = DATA_DIR, sources_dir: Path = SOURCES_DIR) -> list[str]:
    """Differences between the manifest and data/ (empty when consistent)."""
    problems: list[str] = []
    cited = cited_documents(data_dir)
    commits = archive_commits(data_dir)
    manifest = load_manifest(sources_dir)
    seen: set[tuple[str, str]] = set()
    for vendor, entries in manifest.items():
        for e in entries:
            key = (vendor, str(e.get("document_id")))
            where = f"sources/{vendor}.yaml {key[1]}"
            if key in seen:
                problems.append(f"{where}: listed more than once")
                continue
            seen.add(key)
            kind = e.get("kind")
            if kind not in KINDS:
                problems.append(f"{where}: kind must be one of {sorted(KINDS)}")
            printed = e.get("printed_as")
            if printed is not None and (
                not isinstance(printed, list)
                or not printed
                or not all(isinstance(n, str) and n.strip() for n in printed)
            ):
                problems.append(f"{where}: printed_as must be a list of names")
            gone = e.get("not_available_since")
            if gone is not None and not (
                isinstance(gone, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", gone)
            ):
                problems.append(
                    f"{where}: not_available_since must be a YYYY-MM-DD string"
                )
            account = e.get("account_required")
            if account is not None and (account is not True or kind != "pdf"):
                problems.append(
                    f"{where}: account_required is only `true`, on a pdf source"
                )
            if kind == "pdf":
                sha = e.get("sha256")
                if sha is not None and (
                    len(str(sha)) != 64
                    or any(c not in "0123456789abcdef" for c in str(sha))
                ):
                    problems.append(f"{where}: sha256 must be 64 lower-case hex digits")
                if (sha is None) != (e.get("sha256_checked") is None):
                    problems.append(f"{where}: sha256 and sha256_checked go together")
            if kind == "git":
                if not e.get("commit"):
                    problems.append(f"{where}: a git source needs its commit")
                else:
                    other = sorted(commits.get(key, set()) - {str(e["commit"])})
                    if other:
                        problems.append(
                            f"{where}: records link to commit(s) {', '.join(other)}, "
                            f"not {e['commit']}"
                        )
            citations = cited.get(key)
            if not citations:
                problems.append(f"{where}: no record or revision map cites it")
                continue
            listed = Cited(vendor, key[1], *(str(e.get(f)) for f in _FIELDS[1:]))
            for c in sorted(citations, key=str):
                if c != listed:
                    diff = [
                        f"{f} {getattr(c, f)!r} (manifest {getattr(listed, f)!r})"
                        for f in _FIELDS[1:]
                        if getattr(c, f) != getattr(listed, f)
                    ]
                    problems.append(f"{where}: data cites " + ", ".join(diff))
    for key in sorted(set(cited) - seen):
        problems.append(
            f"{key[1]} ({key[0]}) is cited in data/ but not in sources/{key[0]}.yaml"
        )
    return problems


def fetch_pdf(url: str, timeout: float = 60.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    if not data.startswith(b"%PDF-"):
        raise ValueError("the response is not a PDF file")
    return data


def fetch_sha256(url: str, timeout: float = 60.0) -> str:
    return hashlib.sha256(fetch_pdf(url, timeout)).hexdigest()


def _squash(text: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", text.upper())


def identity_problem(
    text: str, document_id: str, revision: str, printed_as: tuple[str, ...] = ()
) -> str | None:
    """Why ``text`` (a PDF's text) does not read as ``document_id`` at ``revision``.

    A link that answers can still serve the wrong file, so the fetched PDF must
    name its own document id and revision. Spacing, case and punctuation are
    ignored ("ES_LPC804" matches "ES LPC804"). The revision counts when it
    follows "Rev", "Rev.", "Revision" or "Version" (a revision of
    more than one word, such as "Release 13", counts as it stands), or when it is glued to the id as TI
    prints it ("SLAZ268AB"). Where the file never prints the id the manifest
    uses (NXP's "LPC55S0x/LPC550x" for LPC55S0x_LPC550x_ES), the entry's
    ``printed_as`` gives the name it does print. A row of a revision history table does not count,
    since a newer file keeps the older rows.
    """
    flat = _squash(text)
    doc = _squash(document_id)
    names = [doc, *(_squash(n) for n in printed_as)]
    if not any(n and n in flat for n in names):
        return f"the PDF does not name {document_id}"
    rev = re.escape(revision.strip())
    end = r"(?![0-9A-Za-z]|\.\d)"
    if " " in revision.strip():  # worded, such as "Release 13"
        words = r"\s+".join(re.escape(w) for w in revision.split())
        pattern = rf"\b{words}{end}"
    else:
        pattern = rf"\b(?:Rev(?:ision)?|Version)\.?\s*{rev}{end}"
    if re.search(pattern, text, re.IGNORECASE):
        return None
    if doc + _squash(revision) in flat:
        return None
    return f"the PDF does not show revision {revision}"


def pdf_text(data: bytes) -> str | None:
    """The PDF's text by pdftotext, or None where pdftotext is not installed."""
    exe = shutil.which("pdftotext")
    if exe is None:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "doc.pdf"
        src.write_bytes(data)
        out = subprocess.run(
            [exe, "-layout", str(src), "-"],
            capture_output=True,
            timeout=120,
            check=False,
        )
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def fetch(
    sources_dir: Path = SOURCES_DIR,
    write: bool = False,
    only: set[str] | None = None,
) -> int:
    """Download every pdf source, compare (and with ``write`` record) its SHA-256.

    Where pdftotext is installed, each file must also name its own document id
    and revision (``identity_problem``); one that does not is reported as
    WRONG FILE and makes the run fail, like a changed checksum.
    """
    status = 0
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    for file in sorted(sources_dir.glob("*.yaml")):
        text = file.read_text(encoding="utf-8")
        doc = _load(file) or {}
        changed = False
        for e in doc.get("documents") or []:
            if e.get("kind") != "pdf":
                continue
            name = e["document_id"]
            if only and name not in only:
                continue
            if e.get("not_available_since"):
                print(
                    f"{name}: not fetched, the vendor no longer serves {e['url']} "
                    f"(found {e['not_available_since']}); the records cite this revision"
                )
                continue
            if e.get("account_required"):
                print(
                    f"{name}: not fetched, {e['url']} needs a vendor account; "
                    f"compare a signed-in download with sha256 {e.get('sha256')}"
                )
                continue
            try:
                data = fetch_pdf(e["url"])
            except (OSError, urllib.error.URLError, ValueError) as exc:
                print(f"{name}: could not fetch {e['url']}: {exc}")
                status = max(status, 2)
                continue
            sha = hashlib.sha256(data).hexdigest()
            body = pdf_text(data)
            if body is not None:
                why = identity_problem(
                    body,
                    name,
                    str(e["document_revision"]),
                    tuple(e.get("printed_as") or ()),
                )
                if why:
                    head = " | ".join(
                        ln.strip() for ln in body.splitlines() if ln.strip()
                    )
                    print(
                        f"{name}: WRONG FILE? {e['url']}: {why}; it opens: {head[:200]}"
                    )
                    status = max(status, 1)
            recorded = e.get("sha256")
            if recorded is None:
                print(f"{name}: sha256 {sha} (not recorded yet)")
                if write:
                    text = _set_sha(text, name, sha, today)
                    changed = True
            elif recorded == sha:
                print(f"{name}: unchanged ({sha})")
            else:
                print(f"{name}: CHANGED: recorded {recorded}, the URL now serves {sha}")
                status = max(status, 1)
        if changed:
            file.write_text(text, encoding="utf-8")
    return status


def _set_sha(text: str, document_id: str, sha: str, day: str) -> str:
    """Fill ``sha256: null`` / ``sha256_checked: null`` of one entry, keeping comments."""
    marker = f"- document_id: {document_id}\n"
    start = text.index(marker)
    end = text.find("\n- document_id:", start + len(marker))
    end = len(text) if end < 0 else end
    block = text[start:end]
    block = block.replace("  sha256: null", f"  sha256: {sha}", 1)
    block = block.replace("  sha256_checked: null", f"  sha256_checked: '{day}'", 1)
    return text[:start] + block + text[end:]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true", help="offline: manifest vs data/")
    g.add_argument(
        "--fetch", action="store_true", help="download pdf sources and compare sha256"
    )
    p.add_argument(
        "--write",
        action="store_true",
        help="with --fetch: record missing sha256 values",
    )
    p.add_argument(
        "--only",
        action="append",
        metavar="DOCUMENT_ID",
        help="with --fetch: only these documents (repeatable)",
    )
    p.add_argument("--data", type=Path, default=DATA_DIR)
    p.add_argument("--sources", type=Path, default=SOURCES_DIR)
    args = p.parse_args(argv)
    if args.check:
        try:
            problems = check(args.data, args.sources)
        except (OSError, yaml.YAMLError, KeyError) as exc:
            print(f"could not read the manifest or data: {exc}")
            return 2
        for line in problems:
            print(line)
        if not problems:
            n = sum(len(v) for v in load_manifest(args.sources).values())
            print(f"sources/: {n} documents, consistent with {args.data}")
        return 1 if problems else 0
    return fetch(args.sources, write=args.write, only=set(args.only or ()))


if __name__ == "__main__":
    sys.exit(main())
