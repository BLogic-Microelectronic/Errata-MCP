"""The shipped nRF54L10 data (Nordic errata documents for revisions 1 and 2)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nordic" / "nrf54l" / "errata-nrf54l10.yaml").is_file(),
    reason="nRF54L10 data not present",
)

# Anomaly numbers listed in the revision 2 document, all inherited from revision 1.
REV2 = {
    1, 6, 7, 8, 10, 13, 16, 17, 18, 20, 21, 22, 23, 24, 25, 26, 30, 37, 39, 41,
    44, 47, 48, 49, 50, 54, 58, 59, 63, 100, 102, 103, 105, 111, 114,
}  # fmt: skip
# Listed only in the revision 1 document; revision 2 lists it as fixed.
REV1_ONLY = {31}
DOCUMENTS = {
    "nRF54L10-Rev2-Errata": ("nRF54L10 Revision 2 Errata", "v1.1", "2026-05-12"),
    "nRF54L10-Rev1-Errata": ("nRF54L10 Revision 1 Errata", "v1.1", "2026-05-12"),
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def core_tools(dataset):
    return make_core_tools(dataset)


@pytest.fixture(scope="module")
def query_tools(dataset):
    return make_query_tools(dataset)


def nrf54l10(dataset):
    return [
        r
        for r in dataset.records
        if r.vendor == "nordic" and r.part_numbers[0].startswith("nRF54L10")
    ]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in nrf54l10(dataset)]
    assert len(numbers) == len(set(numbers)) == 36
    assert set(numbers) == REV2 | REV1_ONLY
    assert 56 not in numbers  # configuration entry, not covered
    assert 32 not in numbers  # in the revision 1 history only, no longer listed
    assert 33 not in numbers  # an nRF54L15 anomaly, not in the nRF54L10 documents


def test_records_follow_the_documents(dataset):
    for r in nrf54l10(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf54l-l10-")
        assert r.family == "nrf54l"
        assert list(r.part_numbers) == ["nRF54L10"]
        if n in REV1_ONLY:
            assert list(r.affected_silicon_revisions) == ["1"]
            assert r.fixed_in_revision == "2"
            assert r.source.document_id == "nRF54L10-Rev1-Errata"
            assert "/errata_nrf54l10_rev1/" in r.source.url
        else:
            assert list(r.affected_silicon_revisions) == ["1", "2"]
            assert r.fixed_in_revision is None
            assert r.source.document_id == "nRF54L10-Rev2-Errata"
            assert "/errata_nrf54l10_rev2/" in r.source.url
        title, version, date = DOCUMENTS[r.source.document_id]
        assert r.source.title == title
        assert r.source.document_revision == version
        assert r.source.date == date
        assert r.source.section == f"Anomaly {n}"
        assert r.source.url.startswith("https://docs.nordicsemi.com/r/bundle/")
        assert r.source.url.endswith(f"/anomaly_l10_{n}.html")


def test_ids_differ_from_nrf54l15(dataset):
    ids = {r.id for r in nrf54l10(dataset)}
    others = {r.id for r in dataset.records if r.part_numbers[0] == "nRF54L15"}
    assert ids and not ids & others


def test_only_anomaly_103_has_unverified_part_numbers(dataset):
    unverified = {number(r): r.unverified_fields for r in nrf54l10(dataset)}
    assert unverified.pop(103) == ("part_numbers",)
    assert all(not fields for fields in unverified.values())


def test_vpr_anomalies_name_the_vpr(dataset):
    for r in nrf54l10(dataset):
        if number(r) in {16, 17, 18}:
            assert r.peripheral == "core"
            assert "vpr" in r.tags
            assert any("VPR processor" in c for c in r.trigger_conditions)


@pytest.mark.parametrize(
    ("revision", "expected", "count"),
    [
        ("QFAA-B00", "2", 35),
        ("QGAA-B00", "2", 35),
        ("QDAA-B00", "2", 35),
        ("AAB0", "2", 35),
        ("B", "2", 35),
        ("QFAA-A00", "1", 36),
        ("A", "1", 36),
        ("1", "1", 36),
    ],
)
def test_revision_readings(core_tools, revision, expected, count):
    out = core_tools["get_errata"](chip="nRF54L10", silicon_revision=revision)
    assert out["silicon_revision"] == expected
    assert out["count"] == count


def test_check_before_coding_power_on_revision_2(query_tools):
    out = query_tools["check_before_coding"](
        chip="nRF54L10", peripheral="power", silicon_revision="QFAA-B00"
    )
    assert out["silicon_revision"] == "2"
    refs = {e["vendor_ref"] for e in out["errata"]}
    assert {"Anomaly 37", "Anomaly 47"} <= refs
    assert "Anomaly 31" not in refs
    fixed = {r["id"]: r for r in out["not_affecting_this_revision"]}
    assert (
        fixed["nordic-nrf54l-l10-power-system-on-sleep-current"]["fixed_in_revision"]
        == "2"
    )
    assert all("docs.nordicsemi.com" in e["source_url"] for e in out["errata"])


def test_sister_chips_resolve_to_their_own_data(dataset, core_tools):
    assert dataset.find_chip("nRF54L10").part_numbers == ("nRF54L10",)
    assert dataset.find_chip("nRF54L15").part_numbers == ("nRF54L15",)
    assert all("nRF54L10" not in c.part_numbers for c in dataset.find_chips("nRF54L05"))
    out = core_tools["get_errata"](chip="nRF54L15")
    assert not any(e["id"].startswith("nordic-nrf54l-l10-") for e in out["errata"])
    out = core_tools["get_errata"](chip="nRF54L10")
    assert all(e["id"].startswith("nordic-nrf54l-l10-") for e in out["errata"])
