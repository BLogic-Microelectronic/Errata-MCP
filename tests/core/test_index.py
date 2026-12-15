"""The prebuilt index (src/core/index.py): same data set, and never stale."""

from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

import pytest
from mcu_errata_mcp.core import index
from mcu_errata_mcp.core.loader import _load

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "data"
DATA = ROOT / "data"


@pytest.fixture
def data_copy(tmp_path):
    shutil.copytree(FIXTURES, tmp_path / "data")
    return tmp_path / "data"


def test_loading_from_the_index_gives_the_same_dataset(data_copy):
    plain = _load(data_copy, check_schema=True)
    index.build_index(data_copy)
    assert (data_copy / index.INDEX_NAME).is_file()
    from_index = _load(data_copy, check_schema=True)
    assert from_index.records == plain.records
    assert from_index.revision_maps == plain.revision_maps


def test_every_file_is_read_from_the_index(data_copy):
    index.build_index(data_copy)
    docs = list(index.documents(data_copy))
    assert docs and all(doc is not None for _, _, doc in docs)


def test_a_changed_file_is_parsed_again(data_copy):
    index.build_index(data_copy)
    file = next(p for p in index.data_files(data_copy) if p.name.startswith("errata-"))
    text = file.read_text(encoding="utf-8")
    first_title = next(line for line in text.splitlines() if line.strip().startswith("title:"))
    changed = first_title.replace("title:", "title: Changed", 1)
    file.write_text(text.replace(first_title, changed, 1), encoding="utf-8")
    entries = {f: doc for f, _, doc in index.documents(data_copy)}
    assert entries[file] is None
    ds = _load(data_copy, check_schema=True)
    assert any(r.title.startswith("Changed") for r in ds.records)


def test_a_broken_or_foreign_index_is_ignored(data_copy):
    (data_copy / index.INDEX_NAME).write_bytes(b"not gzip")
    assert index.read_index(data_copy) == {}
    payload = json.dumps({"format": 999, "files": {}}).encode()
    (data_copy / index.INDEX_NAME).write_bytes(gzip.compress(payload))
    assert index.read_index(data_copy) == {}
    assert all(doc is None for _, _, doc in index.documents(data_copy))


def test_the_index_file_is_not_taken_for_data(data_copy):
    index.build_index(data_copy)
    _load(data_copy, check_schema=True)  # no "use .yaml" or layout problem


def test_every_shipped_file_fits_in_the_index(tmp_path):
    out = index.build_index(DATA, tmp_path / index.INDEX_NAME)
    stored = json.loads(gzip.decompress(out.read_bytes()))["files"]
    assert sorted(stored) == [p.relative_to(DATA).as_posix() for p in index.data_files(DATA)]


def test_the_build_is_reproducible(data_copy, tmp_path):
    a = index.build_index(data_copy, tmp_path / "a.json.gz").read_bytes()
    b = index.build_index(data_copy, tmp_path / "b.json.gz").read_bytes()
    assert a == b
