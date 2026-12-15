"""The shipped nRF9151 data (Nordic errata documents for revisions 1 and 2)."""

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

# Anomaly numbers listed in the nRF9151 Revision 2 Errata, v1.0, all inherited
# from Revision 1 (whose v1.0 lists the same 18); none is fixed.
ANOMALIES = {1, 2, 4, 6, 7, 9, 15, 21, 23, 24, 26, 28, 29, 30, 31, 32, 33, 36}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def nrf9151(dataset):
    return [r for r in dataset.records if list(r.part_numbers) == ["nRF9151"]]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf9151(dataset)]
    assert sorted(numbers) == sorted(ANOMALIES)


def test_records_cite_their_anomaly_page(dataset):
    for r in nrf9151(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf91-151-")
        assert r.family == "nrf91"
        assert list(r.affected_silicon_revisions) == ["1", "2"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF9151-Rev2-Errata"
        assert r.source.document_revision == "v1.0"
        assert r.source.date == "2025-07-01"
        assert r.source.section == f"Anomaly {n}"
        assert r.source.url.endswith(f"nrf9151/rev2/latest/anomaly_151_{n}.html")
        assert not r.unverified_fields


def test_only_anomaly_2_has_no_workaround(dataset):
    none = {number(r) for r in nrf9151(dataset) if r.workaround.status.value == "none"}
    assert none == {2}


@pytest.mark.parametrize(
    "revision,name", [("LACA-A0A", "1"), ("1", "1"), ("LACA-A1A", "2"), ("2", "2")]
)
def test_revision_readings(dataset, revision, name):
    out = make_core_tools(dataset)["get_errata"](chip="nRF9151", silicon_revision=revision)
    assert out["silicon_revision"] == name
    assert out["count"] == 18


def test_bare_letter_is_ambiguous(dataset):
    chip = dataset.find_chip("nRF9151")
    assert [r.name for r in dataset.revisions_for_id_value(chip, "A")] == ["1", "2"]
    assert dataset.resolve_revision(chip, "A") is None


def test_revision_map_cites_revision_2(dataset):
    chip = dataset.find_chip("nRF9151")
    assert [(r.name, list(r.aliases)) for r in dataset.revisions_for_id_value(chip, "A")] == [
        ("1", ["LACA-A0A"]),
        ("2", ["LACA-A1A"]),
    ]


def test_check_before_coding_saadc(dataset):
    out = make_query_tools(dataset)["check_before_coding"](
        chip="nRF9151", peripheral="saadc", silicon_revision="LACA-A1A"
    )
    assert {e["vendor_ref"] for e in out["errata"]} == {"Anomaly 9", "Anomaly 28"}
    assert all("errata_nrf9151_rev2" in e["source_url"] for e in out["errata"])


def test_same_build_code_as_nrf9161_stays_separate(dataset):
    tools = make_core_tools(dataset)
    a = tools["get_errata"](chip="nRF9151", silicon_revision="LACA-A0A")
    b = tools["get_errata"](chip="nRF9161", silicon_revision="LACA-A0A")
    assert all(e["id"].startswith("nordic-nrf91-151-") for e in a["errata"])
    assert all(e["id"].startswith("nordic-nrf91-161-") for e in b["errata"])
