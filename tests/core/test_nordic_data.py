"""The shipped nRF52840 data (Nordic errata documents for revisions 1, 2 and 3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.core.validate import validate_dirs

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic").is_dir(), reason="shipped data not present"
)

# Anomaly numbers listed in each errata document.
REV3 = {
    20,
    36,
    55,
    66,
    78,
    81,
    87,
    122,
    136,
    153,
    155,
    166,
    170,
    171,
    172,
    173,
    174,
    176,
    179,
    183,
    184,
    187,
    190,
    191,
    193,
    194,
    195,
    196,
    198,
    199,
    204,
    208,
    209,
    210,
    212,
    213,
    214,
    215,
    216,
    218,
    219,
    228,
    233,
    236,
    237,
    241,
    242,
    243,
    244,
    245,
    246,
    248,
    252,
    266,
    270,
    275,
    276,
    277,
    279,
}
REV1_ONLY = {192, 197, 201, 202}
QIAA_CKAA_ONLY = {166, 171, 187, 199, 279}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def nordic(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF52840")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_data_is_valid():
    problems, _ = validate_dirs([DATA_DIR])
    assert problems == []


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nordic(dataset)]
    assert len(numbers) == len(set(numbers))
    assert set(numbers) == REV3 | REV1_ONLY


def test_revisions_follow_the_documents(dataset):
    for r in nordic(dataset):
        n = number(r)
        if n in REV1_ONLY:
            assert list(r.affected_silicon_revisions) == ["1"]
            assert r.fixed_in_revision == "2"
            assert r.source.document_id == "nRF52840-Rev1-Errata"
        else:
            assert list(r.affected_silicon_revisions) == ["1", "2", "3"]
            assert r.fixed_in_revision is None
            assert r.source.document_id == "nRF52840-Rev3-Errata"
        assert r.source.section == f"Anomaly {n}"
        assert f"anomaly_840_{n}.html" in r.source.url


def test_variant_only_anomalies(dataset):
    for r in nordic(dataset):
        expect = (
            {"nRF52840-QIAA", "nRF52840-CKAA"}
            if number(r) in QIAA_CKAA_ONLY
            else {"nRF52840"}
        )
        assert set(r.part_numbers) == expect


@pytest.mark.parametrize(
    ("revision", "expected"),
    [
        ("QIAA-F00", "3"),
        ("F", "3"),
        ("AAF0", "3"),
        ("0x41414630", "3"),
        ("QIAA-D00", "2"),
        ("CKAA-C00", "1"),
        ("2", "2"),
    ],
)
def test_revision_readings(tools, revision, expected):
    out = tools["get_errata"](chip="nRF52840", silicon_revision=revision)
    assert out["silicon_revision"] == expected


def test_counts_per_revision(tools):
    assert tools["get_errata"](chip="nRF52840")["count"] == 63
    assert tools["get_errata"](chip="nRF52840", silicon_revision="1")["count"] == 63
    assert tools["get_errata"](chip="nRF52840", silicon_revision="3")["count"] == 59


def test_qfaa_leaves_out_qiaa_ckaa_anomalies(tools):
    out = tools["get_errata"](chip="nRF52840-QFAA", silicon_revision="QFAA-F00")
    assert out["count"] == 54
    assert not any(e["peripheral"] == "usbd" for e in out["errata"])


def test_series_name_keeps_variant_only_anomalies(tools):
    out = tools["get_errata"](chip="nRF52840", peripheral="usbd")
    ids = {e["id"] for e in out["errata"]}
    assert len(ids) == 4
    out = tools["get_errata"](chip="nRF52840-QIAA", peripheral="usbd")
    assert {e["id"] for e in out["errata"]} == ids


@pytest.mark.parametrize(
    ("synonym", "canonical"),
    [
        ("saadc", "adc"),
        ("twim", "i2c"),
        ("spim", "spi"),
        ("gpiote", "gpio"),
        ("nfct", "nfc"),
        ("nvmc", "flash"),
    ],
)
def test_nordic_peripheral_names(tools, synonym, canonical):
    out = tools["get_errata"](chip="nRF52840", peripheral=synonym)
    assert out["peripheral"] == canonical
    assert out["count"] > 0


def test_revision_hint_reads_as_prose(tools):
    note = tools["get_errata"](chip="nRF52840")["notes"][0]
    assert "Package marking or FICR INFO.VARIANT:" in note
