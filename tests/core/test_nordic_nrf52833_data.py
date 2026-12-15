"""The shipped nRF52833 data (Nordic errata documents for revisions 1 and 2)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in both the revision 1 and revision 2 documents.
ANOMALIES = {
    20, 36, 55, 66, 78, 87, 136, 170, 173, 176, 183, 184, 187, 190, 194, 196,
    210, 212, 218, 219, 223, 225, 228, 233, 237, 241, 243, 245, 246, 248, 251,
    252, 258, 263, 266, 267, 268, 271, 275, 276, 277, 279,
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def nrf52833(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF52833")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf52833(dataset)]
    assert len(numbers) == len(set(numbers)) == 42
    assert set(numbers) == ANOMALIES


def test_records_follow_the_revision_2_document(dataset):
    for r in nrf52833(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf52-833-")
        assert list(r.part_numbers) == ["nRF52833"]
        assert list(r.affected_silicon_revisions) == ["1", "2"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF52833-Rev2-Errata"
        assert r.source.document_revision == "v1.4"
        assert r.source.section == f"Anomaly {n}"
        assert f"anomaly_833_{n}.html" in r.source.url


@pytest.mark.parametrize(
    ("revision", "expected"),
    [("QIAA-B00", "2"), ("AAB0", "2"), ("CJAA-B0", "2"), ("QDAA-A00", "1"), ("A", "1")],
)
def test_revision_readings(tools, revision, expected):
    out = tools["get_errata"](chip="nRF52833", silicon_revision=revision)
    assert out["silicon_revision"] == expected
    assert out["count"] == 42


def test_other_nrf52_chips_unchanged(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    assert tools["get_errata"](chip="nRF52832")["count"] == 73
    out = tools["get_errata"](chip="nRF52833")
    assert all(e["id"].startswith("nordic-nrf52-833-") for e in out["errata"])
