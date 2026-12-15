"""The shipped nRF54LM20A data (Nordic errata document for revision 1)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
NRF54L = DATA_DIR / "nordic" / "nrf54l"

pytestmark = pytest.mark.skipif(
    not (NRF54L / "errata-nrf54lm20a.yaml").is_file(), reason="shipped data not present"
)

# Anomaly numbers listed in the nRF54LM20A Revision 1 Errata, v1.0.
ANOMALIES = {7, 8, 20, 26, 30, 37, 39, 44, 47, 49, 50, 54, 59, 63, 69, 102, 104, 105, 111, 114}
# Anomalies with no nRF54L15 record of the same number.
NEW = {69, 104}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def lm20a(dataset):
    return [r for r in dataset.records if list(r.part_numbers) == ["nRF54LM20A"]]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in lm20a(dataset)]
    assert sorted(numbers) == sorted(ANOMALIES)


def test_records_cite_their_anomaly_page(dataset):
    for r in lm20a(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf54l-lm20a-")
        assert r.family == "nrf54l"
        assert list(r.affected_silicon_revisions) == ["1"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF54LM20A-Rev1-Errata"
        assert r.source.document_revision == "v1.0"
        assert r.source.section == f"Anomaly {n}"
        assert r.source.url.endswith(f"nrf54lm20a/rev1/latest/anomaly_20a_{n}.html")
        assert not r.unverified_fields


def test_shared_anomalies_reuse_the_nrf54l15_wording():
    def by_number(name):
        recs = yaml.safe_load((NRF54L / name).read_text())["records"]
        return {int(r["vendor_ref"].split()[1]): r for r in recs}

    l15, lm = by_number("errata-nrf54l15.yaml"), by_number("errata-nrf54lm20a.yaml")
    assert NEW.isdisjoint(l15)
    for n in ANOMALIES - NEW:
        for key in ("title", "description_summary", "trigger_conditions", "workaround"):
            assert lm[n][key] == l15[n][key], (n, key)


@pytest.mark.parametrize("revision", ["PAAA-B00", "B", "1"])
def test_revision_readings(dataset, revision):
    out = make_core_tools(dataset)["get_errata"](chip="nRF54LM20A", silicon_revision=revision)
    assert out["silicon_revision"] == "1"
    assert out["count"] == 20


def test_check_before_coding_spim(dataset):
    out = make_query_tools(dataset)["check_before_coding"](
        chip="nRF54LM20A", peripheral="spim", silicon_revision="PAAA-B00"
    )
    assert {e["vendor_ref"] for e in out["errata"]} >= {"Anomaly 8", "Anomaly 69"}
    assert all("errata_nrf54lm20a_rev1" in e["source_url"] for e in out["errata"])


def test_nrf54l15_ids_stay_separate(dataset):
    out = make_core_tools(dataset)["get_errata"](chip="nRF54L15", silicon_revision="1")
    assert not any(e["id"].startswith("nordic-nrf54l-lm20a-") for e in out["errata"])
