"""Prebuilt index of the parsed data files, so start-up skips YAML parsing.

Parsing about 860 YAML files is most of the server's start-up time; reading
the same documents from one compressed JSON file takes a fraction of a second.
The package build (setup.py) writes ``index.json.gz`` next to the bundled
data. The loader uses an entry only when the SHA-256 of the YAML file on disk
equals the one stored with it, and parses the YAML for every other file, so a
stale or partial index changes nothing but the speed.

This module imports nothing from the rest of the package, so setup.py can
load it on its own while building, before any dependency but PyYAML is there.
"""

from __future__ import annotations

import gzip
import hashlib
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

INDEX_NAME = "index.json.gz"
FORMAT = 1

# The C (libyaml) parser reads the bundled data about seven times faster than
# the pure-Python one and builds the same objects. PyYAML ships it in its
# wheels; fall back to the Python loader where libyaml is missing.
_SafeBase = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


class DataLoader(_SafeBase):  # type: ignore[valid-type,misc]
    """Safe YAML loader that keeps dates as strings (the schema wants 'YYYY-MM-DD' or, v0.4, 'YYYY-MM')."""


DataLoader.yaml_implicit_resolvers = {
    ch: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for ch, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def data_files(root: Path) -> list[Path]:
    """The data files the loader reads, in its order."""
    return sorted(root.glob("*/*/*.yaml"))


def build_index(root: str | Path, out: str | Path | None = None) -> Path:
    """Parse every data file under ``root`` and write the index (default: ``root/index.json.gz``).

    A file whose parsed document does not survive a JSON round trip unchanged
    (or does not parse) is left out; the loader then parses it from YAML.
    """
    root = Path(root)
    files: dict[str, dict[str, Any]] = {}
    for file in data_files(root):
        raw = file.read_bytes()
        try:
            doc = yaml.load(raw.decode("utf-8"), Loader=DataLoader)
        except (yaml.YAMLError, UnicodeDecodeError):
            continue
        try:
            if json.loads(json.dumps(doc)) != doc:
                continue
        except (TypeError, ValueError):
            continue
        rel = file.relative_to(root).as_posix()
        files[rel] = {"sha256": hashlib.sha256(raw).hexdigest(), "doc": doc}
    target = Path(out) if out is not None else root / INDEX_NAME
    payload = json.dumps({"format": FORMAT, "files": files}, separators=(",", ":"), sort_keys=True)
    # mtime=0 keeps the file byte-identical across builds of the same data.
    target.write_bytes(gzip.compress(payload.encode("utf-8"), compresslevel=6, mtime=0))
    return target


def read_index(root: Path) -> dict[str, dict[str, Any]]:
    """The index entries under ``root``, or none when there is no usable index."""
    path = root / INDEX_NAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(gzip.decompress(path.read_bytes()))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        return {}
    files = data.get("files")
    return files if isinstance(files, dict) else {}


def documents(root: Path) -> Iterator[tuple[Path, bytes, Any]]:
    """(file, raw bytes, parsed document or None) for each data file under ``root``.

    The document comes from the index when its stored SHA-256 matches the
    file's bytes; otherwise it is None and the caller parses the YAML.
    """
    index = read_index(root)
    for file in data_files(root):
        raw = file.read_bytes()
        entry = index.get(file.relative_to(root).as_posix())
        if entry is not None and entry.get("sha256") == hashlib.sha256(raw).hexdigest():
            yield file, raw, entry.get("doc")
        else:
            yield file, raw, None
