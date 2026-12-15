"""The shipped nRF52810 data (Nordic errata documents for revisions 1 to 3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in the revision 2 and revision 3 documents.
LATER = {
    15, 20, 31, 36, 66, 68, 77, 78, 81, 83, 88, 136, 155, 156, 173, 176, 179,
    183, 184, 204, 210, 212, 213, 219, 237, 241, 242, 245, 246, 252, 262, 266,
    275, 276, 277,
}  # fmt: skip
# Listed only in the revision 1 document.
REV1_ONLY = {150, 192, 201}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def nrf52810(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF52810")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf52810(dataset)]
    assert len(numbers) == len(set(numbers)) == 38
    assert set(numbers) == LATER | REV1_ONLY


def test_records_cite_the_newest_document_that_lists_them(dataset):
    for r in nrf52810(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf52-810-")
        assert list(r.part_numbers) == ["nRF52810"]
        assert r.source.section == f"Anomaly {n}"
        if n in REV1_ONLY:
            assert list(r.affected_silicon_revisions) == ["1"]
            assert r.fixed_in_revision == "2"
            assert r.source.document_id == "nRF52810-Rev1-Errata"
            assert r.source.document_revision == "v2.0"
            assert f"rev1/latest/anomaly_810_{n}.html" in r.source.url
        else:
            assert list(r.affected_silicon_revisions) == ["1", "2", "3"]
            assert r.fixed_in_revision is None
            assert r.source.document_id == "nRF52810-Rev3-Errata"
            assert r.source.document_revision == "v1.3"
            assert f"rev3/latest/anomaly_810_{n}.html" in r.source.url


@pytest.mark.parametrize(
    ("revision", "count"),
    [
        ("CAAA-A00", 38),
        ("QFAA-B00", 38),
        ("QCAA-C10", 38),
        ("1", 38),
        ("QFAA-D00", 35),
        ("E", 35),
        ("QCAA-E00", 35),
    ],
)
def test_every_package_marking_reads_as_its_revision(tools, revision, count):
    out = tools["get_errata"](chip="nRF52810", silicon_revision=revision)
    assert out["count"] == count


def test_revision_one_letters(dataset):
    chip = dataset.find_chip("nRF52810")
    for code in ("A", "B", "C"):
        assert [r.name for r in dataset.revisions_for_id_value(chip, code)] == ["1"]


def test_other_nrf52_chips_unchanged(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    assert tools["get_errata"](chip="nRF52832")["count"] == 73
    assert tools["get_errata"](chip="nRF52833")["count"] == 42
    assert tools["get_errata"](chip="nRF52820")["count"] == 29
    assert tools["get_errata"](chip="nRF52811")["count"] == 44
    out = tools["get_errata"](chip="nRF52810")
    assert all(e["id"].startswith("nordic-nrf52-810-") for e in out["errata"])
