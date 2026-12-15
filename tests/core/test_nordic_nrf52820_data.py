"""The shipped nRF52820 data (Nordic errata documents for revisions 2 and 3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in both the revision 2 and revision 3 documents.
ANOMALIES = {
    20, 36, 66, 78, 136, 173, 176, 184, 187, 210, 219, 223, 225, 228, 233,
    243, 245, 246, 248, 251, 258, 263, 265, 268, 269, 272, 275, 277, 279,
}  # fmt: skip


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def nrf52820(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF52820")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf52820(dataset)]
    assert len(numbers) == len(set(numbers)) == 29
    assert set(numbers) == ANOMALIES


def test_records_follow_the_revision_3_document(dataset):
    for r in nrf52820(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf52-820-")
        assert list(r.part_numbers) == ["nRF52820"]
        assert list(r.affected_silicon_revisions) == ["2", "3"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF52820-Rev3-Errata"
        assert r.source.document_revision == "v1.4"
        assert r.source.section == f"Anomaly {n}"
        assert f"anomaly_820_{n}.html" in r.source.url


@pytest.mark.parametrize(
    ("revision", "expected"),
    [("QDAA-D00", "3"), ("CFAA-D0", "3"), ("D", "3"), ("QDAA-C00", "2"), ("C", "2")],
)
def test_revision_readings(tools, revision, expected):
    out = tools["get_errata"](chip="nRF52820", silicon_revision=revision)
    assert out["silicon_revision"] == expected
    assert out["count"] == 29


def test_pselreset_record_uses_uicr(tools):
    out = tools["get_errata"](chip="nRF52820", peripheral="uicr")
    assert [e["id"] for e in out["errata"]] == [
        "nordic-nrf52-820-uicr-pselreset-pin-mapping"
    ]


def test_other_nrf52_chips_unchanged(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    assert tools["get_errata"](chip="nRF52832")["count"] == 73
    assert tools["get_errata"](chip="nRF52833")["count"] == 42
    out = tools["get_errata"](chip="nRF52820")
    assert all(e["id"].startswith("nordic-nrf52-820-") for e in out["errata"])
