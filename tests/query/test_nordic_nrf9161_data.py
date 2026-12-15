"""The shipped nRF9161 data (Nordic errata document for revision 1)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic" / "nrf91").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in the nRF9161 Revision 1 Errata, v1.0.
ANOMALIES = {1, 2, 4, 6, 7, 9, 15, 21, 23, 24, 26, 28, 29, 30, 31, 32, 33, 36}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def nrf9161(dataset):
    return [r for r in dataset.records if list(r.part_numbers) == ["nRF9161"]]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf9161(dataset)]
    assert sorted(numbers) == sorted(ANOMALIES)


def test_records_cite_their_anomaly_page(dataset):
    for r in nrf9161(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf91-161-")
        assert r.family == "nrf91"
        assert list(r.affected_silicon_revisions) == ["1"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF9161-Rev1-Errata"
        assert r.source.document_revision == "v1.0"
        assert r.source.section == f"Anomaly {n}"
        assert r.source.url.endswith(f"nrf9161/rev1/latest/anomaly_161_{n}.html")
        assert not r.unverified_fields


def test_only_anomaly_2_has_no_workaround(dataset):
    none = {number(r) for r in nrf9161(dataset) if r.workaround.status.value == "none"}
    assert none == {2}


@pytest.mark.parametrize("revision", ["LACA-A0A", "A", "1"])
def test_revision_readings(dataset, revision):
    out = make_core_tools(dataset)["get_errata"](chip="nRF9161", silicon_revision=revision)
    assert out["silicon_revision"] == "1"
    assert out["count"] == 18


def test_check_before_coding_saadc(dataset):
    out = make_query_tools(dataset)["check_before_coding"](
        chip="nRF9161", peripheral="saadc", silicon_revision="LACA-A0A"
    )
    assert {e["vendor_ref"] for e in out["errata"]} == {"Anomaly 9", "Anomaly 28"}
    assert all("errata_nrf9161_rev1" in e["source_url"] for e in out["errata"])
