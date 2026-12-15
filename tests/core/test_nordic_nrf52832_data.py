"""The shipped nRF52832 data (Nordic errata documents for revisions 1, 2 and 3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in the revision 3 document (revision 2 lists the same).
REV3 = {
    12, 15, 20, 31, 36, 51, 54, 55, 58, 64, 66, 67, 68, 72, 74, 75, 76, 77, 78,
    79, 81, 83, 84, 86, 87, 88, 89, 91, 97, 101, 108, 109, 113, 132, 136, 138,
    141, 143, 146, 149, 150, 155, 156, 173, 176, 178, 179, 182, 183, 192, 194,
    196, 201, 204, 210, 212, 213, 218, 219, 220, 241, 245, 252, 262, 266, 275,
    276, 277,
}  # fmt: skip
REV1_ONLY = {102, 106, 107, 163, 181}
NOT_IN_REV1 = {182}
VARIANTS = {
    91: {"nRF52832-CIAA"},
    138: {"nRF52832-QFAA", "nRF52832-QFAB"},
    163: {"nRF52832-QFAB"},
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def nrf52832(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF52832")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf52832(dataset)]
    assert len(numbers) == len(set(numbers)) == 73
    assert set(numbers) == REV3 | REV1_ONLY


def test_ids_do_not_clash_with_nrf52840(dataset):
    for r in nrf52832(dataset):
        assert r.id.startswith("nordic-nrf52-832-")


def test_revisions_follow_the_documents(dataset):
    for r in nrf52832(dataset):
        n = number(r)
        if n in REV1_ONLY:
            assert list(r.affected_silicon_revisions) == ["1"]
            assert r.fixed_in_revision == "2"
            assert r.source.document_id == "nRF52832-Rev1-Errata"
            assert r.source.document_revision == "v2.7"
        else:
            expect = ["2", "3"] if n in NOT_IN_REV1 else ["1", "2", "3"]
            assert list(r.affected_silicon_revisions) == expect
            assert r.fixed_in_revision is None
            assert r.source.document_id == "nRF52832-Rev3-Errata"
            assert r.source.document_revision == "v1.4"
        assert r.source.section == f"Anomaly {n}"
        assert f"anomaly_832_{n}.html" in r.source.url


def test_variant_only_anomalies(dataset):
    for r in nrf52832(dataset):
        assert set(r.part_numbers) == VARIANTS.get(number(r), {"nRF52832"})


@pytest.mark.parametrize(
    ("revision", "expected"),
    [
        ("QFAA-G00", "3"),
        ("G", "3"),
        ("AAG0", "3"),
        ("QFAA-E00", "2"),
        ("CIAA-EA0", "2"),
        ("QFAB-B00", "1"),
        ("1", "1"),
    ],
)
def test_revision_readings(tools, revision, expected):
    out = tools["get_errata"](chip="nRF52832", silicon_revision=revision)
    assert out["silicon_revision"] == expected


def test_counts_per_revision(tools):
    assert tools["get_errata"](chip="nRF52832")["count"] == 73
    assert tools["get_errata"](chip="nRF52832", silicon_revision="1")["count"] == 72
    assert tools["get_errata"](chip="nRF52832", silicon_revision="3")["count"] == 68


def test_variants_filter(tools):
    ciaa = tools["get_errata"](chip="nRF52832-CIAA", silicon_revision="3")
    qfaa = tools["get_errata"](chip="nRF52832-QFAA", silicon_revision="3")
    assert ciaa["count"] == 67
    assert qfaa["count"] == 67
    assert "Anomaly 91" not in str(qfaa)


def test_nrf52840_answers_unchanged(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    out = tools["get_errata"](chip="nRF52840")
    assert not any(e["id"].startswith("nordic-nrf52-832-") for e in out["errata"])


def test_new_peripheral_names(tools):
    for p in ("ficr", "mwu", "ram"):
        assert tools["get_errata"](chip="nRF52832", peripheral=p)["count"] >= 1
