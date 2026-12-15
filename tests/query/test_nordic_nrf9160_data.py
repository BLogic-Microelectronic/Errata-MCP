"""The shipped nRF9160 data (Nordic errata documents for revisions 1 and 2)."""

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

# Anomalies in the nRF9160 Revision 2 Errata v1.0, all inherited from revision 1.
REV2 = {1, 2, 4, 6, 7, 9, 15, 21, 23, 24, 26, 28, 29, 30, 31, 32, 33}
# Revision 1 Errata v1.3 adds anomaly 27, fixed in revision 2.
REV1 = REV2 | {27}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def nrf9160(dataset):
    return [r for r in dataset.records if list(r.part_numbers) == ["nRF9160"]]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    assert sorted(number(r) for r in nrf9160(dataset)) == sorted(REV1)


def test_records_cite_their_document(dataset):
    for r in nrf9160(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf91-160-")
        assert r.source.section == f"Anomaly {n}"
        assert not r.unverified_fields
        if n == 27:
            assert list(r.affected_silicon_revisions) == ["1"]
            assert r.fixed_in_revision == "2"
            assert r.source.document_id == "nRF9160-Rev1-Errata"
            assert r.source.document_revision == "v1.3"
            assert r.source.url.endswith("nrf9160/rev1/latest/anomaly_160_27.html")
        else:
            assert list(r.affected_silicon_revisions) == ["1", "2"]
            assert r.fixed_in_revision is None
            assert r.source.document_id == "nRF9160-Rev2-Errata"
            assert r.source.document_revision == "v1.0"
            assert r.source.url.endswith(f"nrf9160/rev2/latest/anomaly_160_{n}.html")


def test_only_anomaly_2_has_no_workaround(dataset):
    none = {number(r) for r in nrf9160(dataset) if r.workaround.status.value == "none"}
    assert none == {2}


@pytest.mark.parametrize(
    "revision,name,count",
    [("SICA-B0A", "1", 18), ("1", "1", 18), ("SIBA-B1A", "2", 17), ("2", "2", 17)],
)
def test_revision_readings(dataset, revision, name, count):
    out = make_core_tools(dataset)["get_errata"](chip="nRF9160", silicon_revision=revision)
    assert out["silicon_revision"] == name
    assert out["count"] == count


def test_bare_letter_is_ambiguous(dataset):
    chip = dataset.find_chip("nRF9160")
    assert [r.name for r in dataset.revisions_for_id_value(chip, "B")] == ["1", "2"]
    assert dataset.resolve_revision(chip, "B") is None


def test_nrf9161_is_separate(dataset):
    out = make_core_tools(dataset)["get_errata"](chip="nRF9161", silicon_revision="1")
    assert all(e["id"].startswith("nordic-nrf91-161-") for e in out["errata"])


def test_check_before_coding_saadc(dataset):
    out = make_query_tools(dataset)["check_before_coding"](
        chip="nRF9160", peripheral="saadc", silicon_revision="SICA-B1A"
    )
    assert {e["vendor_ref"] for e in out["errata"]} == {"Anomaly 9", "Anomaly 28"}
