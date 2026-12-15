"""The shipped nRF54LM20B data (Nordic errata document for revision 1)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
NRF54L = DATA_DIR / "nordic" / "nrf54l"

pytestmark = pytest.mark.skipif(
    not (NRF54L / "errata-nrf54lm20b.yaml").is_file(), reason="shipped data not present"
)

# Anomaly numbers listed in the nRF54LM20B Revision 1 Errata, v1.0.
ANOMALIES = {7, 8, 20, 26, 30, 37, 39, 44, 47, 49, 50, 54, 59, 63, 69, 102, 104, 105, 111, 114}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def lm20b(dataset):
    return [r for r in dataset.records if list(r.part_numbers) == ["nRF54LM20B"]]


def number(record) -> int:
    return int(record.vendor_ref.removeprefix("Anomaly "))


def test_every_anomaly_once(dataset):
    numbers = [number(r) for r in lm20b(dataset)]
    assert sorted(numbers) == sorted(ANOMALIES)


def test_records_cite_their_anomaly_page(dataset):
    for r in lm20b(dataset):
        n = number(r)
        assert r.id.startswith("nordic-nrf54l-lm20b-")
        assert r.family == "nrf54l"
        assert list(r.affected_silicon_revisions) == ["1"]
        assert r.fixed_in_revision is None
        assert r.source.document_id == "nRF54LM20B-Rev1-Errata"
        assert r.source.document_revision == "v1.0"
        assert r.source.section == f"Anomaly {n}"
        assert r.source.url.endswith(f"nrf54lm20b/rev1/latest/anomaly_20b_{n}.html")
        assert not r.unverified_fields


def test_wording_matches_the_nrf54lm20a():
    def by_number(name):
        recs = yaml.safe_load((NRF54L / name).read_text())["records"]
        return {int(r["vendor_ref"].split()[1]): r for r in recs}

    a, b = by_number("errata-nrf54lm20a.yaml"), by_number("errata-nrf54lm20b.yaml")
    assert set(a) == set(b) == ANOMALIES
    for n in ANOMALIES:
        for key in ("title", "description_summary", "trigger_conditions", "workaround"):
            assert a[n][key] == b[n][key], (n, key)


@pytest.mark.parametrize("revision", ["PAAA-B00", "B", "1"])
def test_revision_readings(dataset, revision):
    out = make_core_tools(dataset)["get_errata"](chip="nRF54LM20B", silicon_revision=revision)
    assert out["silicon_revision"] == "1"
    assert out["count"] == 20


def test_same_build_code_as_nrf54lm20a_stays_separate(dataset):
    tools = make_core_tools(dataset)
    a = tools["get_errata"](chip="nRF54LM20A", silicon_revision="PAAA-B00")
    b = tools["get_errata"](chip="nRF54LM20B", silicon_revision="PAAA-B00")
    assert all(e["id"].startswith("nordic-nrf54l-lm20a-") for e in a["errata"])
    assert all(e["id"].startswith("nordic-nrf54l-lm20b-") for e in b["errata"])
