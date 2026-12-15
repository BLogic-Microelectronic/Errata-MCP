"""The shipped nRF5340 data (Nordic errata document for revision 1)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic" / "nrf53").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in the nRF5340 Revision 1 Errata, v1.9.
ANOMALIES = {
    6, 43, 44, 47, 55, 65, 70, 71, 75, 76, 87, 99, 112, 113, 117, 119, 121, 122,
    133, 134, 135, 136, 137, 138, 140, 152, 153, 154, 155, 157, 158, 159, 160,
    161, 162, 163, 165, 166, 167, 168, 169,
}  # fmt: skip
# Anomaly pages that name only one build code. The QKAA-only pages were
# inherited from Engineering D; their records keep plain nRF5340 with
# part_numbers unverified, so a CLAA query still finds them.
QKAA_ONLY = {
    6, 43, 44, 47, 55, 65, 70, 71, 75, 76, 87, 99, 112, 113, 117, 119, 121, 122,
}  # fmt: skip
CLAA_ONLY = {154, 162}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.fixture(scope="module")
def query_tools(dataset):
    return make_query_tools(dataset)


def nrf5340(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF5340")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf5340(dataset)]
    assert len(numbers) == len(set(numbers)) == 41
    assert set(numbers) == ANOMALIES


def test_records_cite_the_revision_1_document(dataset):
    for r in nrf5340(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf53-")
        assert r.family == "nrf53"
        assert list(r.affected_silicon_revisions) == ["1"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF5340-Rev1-Errata"
        assert r.source.document_revision == "v1.9"
        assert r.source.date == "2024-03-15"
        assert r.source.title == "nRF5340 Revision 1 Errata"
        assert r.source.section == f"Anomaly {n}"
        assert r.source.url == (
            "https://docs.nordicsemi.com/r/bundle/errata_nrf5340_rev1/page/err/"
            f"nrf5340/rev1/latest/anomaly_340_{n}.html"
        )


def test_build_code_only_anomalies(dataset):
    for r in nrf5340(dataset):
        n = number(r)
        if n in CLAA_ONLY:
            expect = ["nRF5340-CLAA"]
        elif n in QKAA_ONLY:
            expect = ["nRF5340-QKAA"]
        else:
            expect = ["nRF5340"]
        assert list(r.part_numbers) == expect
        assert "part_numbers" not in r.unverified_fields


def test_no_workaround_records(dataset):
    none = {number(r) for r in nrf5340(dataset) if r.workaround.status.value == "none"}
    assert none == {134, 138}
    for r in nrf5340(dataset):
        if number(r) in none:
            assert not r.workaround.steps


@pytest.mark.parametrize(
    ("revision", "expected"),
    [("QKAA-D00", "1"), ("CLAA-D00", "1"), ("D", "1"), ("1", "1")],
)
def test_revision_readings(tools, revision, expected):
    out = tools["get_errata"](chip="nRF5340", silicon_revision=revision)
    assert out["silicon_revision"] == expected
    assert out["count"] == 41


def test_package_variants(tools):
    assert tools["get_errata"](chip="nRF5340-QKAA")["count"] == 39
    claa = tools["get_errata"](chip="nRF5340-CLAA")
    assert claa["count"] == 23  # the 18 QKAA-D00 anomalies are left out, with a note
    assert any("18 errata in this chip group apply only to nRF5340-QKAA" in n for n in claa["notes"])


def test_check_before_coding_qspi(query_tools):
    out = query_tools["check_before_coding"](
        chip="nRF5340", peripheral="qspi", silicon_revision="QKAA-D00"
    )
    assert out["silicon_revision"] == "1"
    refs = {e["vendor_ref"] for e in out["errata"]}
    assert refs == {f"Anomaly {n}" for n in (43, 99, 121, 133, 136, 159)}
    assert all("errata_nrf5340_rev1" in e["source_url"] for e in out["errata"])


def test_check_before_coding_synonym(query_tools):
    out = query_tools["check_before_coding"](chip="nRF5340", peripheral="saadc")
    assert {e["vendor_ref"] for e in out["errata"]} >= {"Anomaly 65", "Anomaly 163"}


def test_nrf52_chips_unchanged(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    assert tools["get_errata"](chip="nRF52833")["count"] == 42
