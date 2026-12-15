"""The shipped nRF52805 data (Nordic errata documents for revisions 1 and 2)."""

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
    15, 20, 31, 36, 66, 68, 77, 78, 81, 83, 88, 136, 155, 156, 173, 176, 179,
    184, 210, 212, 217, 219, 237, 241, 242, 245, 246, 262, 266, 276, 277,
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def nrf52805(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF52805")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf52805(dataset)]
    assert len(numbers) == len(set(numbers)) == 31
    assert set(numbers) == ANOMALIES


def test_records_follow_the_revision_2_document(dataset):
    for r in nrf52805(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf52-805-")
        assert list(r.part_numbers) == ["nRF52805"]
        assert list(r.affected_silicon_revisions) == ["1", "2"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF52805-Rev2-Errata"
        assert r.source.document_revision == "v1.3"
        assert r.source.section == f"Anomaly {n}"
        assert f"anomaly_805_{n}.html" in r.source.url


@pytest.mark.parametrize(
    ("revision", "expected"),
    [("CAAA-B00", "2"), ("CAAA-B0", "2"), ("B", "2"), ("CAAA-A00", "1"), ("A", "1")],
)
def test_revision_readings(tools, revision, expected):
    out = tools["get_errata"](chip="nRF52805", silicon_revision=revision)
    assert out["silicon_revision"] == expected
    assert out["count"] == 31


def test_ram_calibration_record(tools):
    out = tools["get_errata"](chip="nRF52805", peripheral="ram")
    assert [e["id"] for e in out["errata"]] == [
        "nordic-nrf52-805-ram-calibration-not-loaded"
    ]


def test_other_nrf52_chips_unchanged(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    assert tools["get_errata"](chip="nRF52832")["count"] == 73
    assert tools["get_errata"](chip="nRF52833")["count"] == 42
    assert tools["get_errata"](chip="nRF52820")["count"] == 29
    assert tools["get_errata"](chip="nRF52811")["count"] == 44
    assert tools["get_errata"](chip="nRF52810")["count"] == 38
    out = tools["get_errata"](chip="nRF52805")
    assert all(e["id"].startswith("nordic-nrf52-805-") for e in out["errata"])
