"""importers/nordic/nordic_freshness.py on generated front pages (no network)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
_spec = importlib.util.spec_from_file_location(
    "nordic_freshness", ROOT / "importers/nordic/nordic_freshness.py"
)
nordic_freshness = importlib.util.module_from_spec(_spec)
sys.modules["nordic_freshness"] = nordic_freshness
_spec.loader.exec_module(nordic_freshness)

pytestmark = pytest.mark.skipif(
    not (DATA / "nordic").is_dir(), reason="data/nordic not present"
)


def page(chip: str, anomalies: list[int], configs: list[int] = ()) -> str:
    links = [f'<a href="anomaly_{chip}_{n}.html">[{n}] Title</a>' for n in anomalies]
    links += [f'<a href="config_{chip}_{n}.html">[{n}] Config</a>' for n in configs]
    return "<html><body>" + "\n".join(links) + "</body></html>"


@pytest.fixture(scope="module")
def docs():
    return nordic_freshness.cited_documents(DATA)


def test_every_document_has_its_front_page(docs):
    assert len(docs) == 23
    c = docs["nRF52840-Rev3-Errata"]
    assert c.chip == "840"
    assert c.front_page.endswith(
        "/errata_nrf52840_rev3/page/err/nrf52840/rev3/latest/err_840.html"
    )
    assert docs["nRF9160-Rev2-Errata"].front_page.endswith(
        "/errata_nrf9160_rev2/page/err/nrf9160/rev2/latest/err_160.html"
    )
    assert docs["nRF9161-Rev1-Errata"].front_page.endswith(
        "/errata_nrf9161_rev1/page/err/nrf9161/rev1/latest/err_161.html"
    )


def test_current_page_has_no_problems(docs):
    c = docs["nRF52840-Rev3-Errata"]
    assert (
        nordic_freshness.compare(c, page("840", sorted(c.anomalies), [249, 254])) == []
    )


def test_older_document_is_judged_against_every_record_of_the_chip(docs):
    old = docs["nRF52840-Rev1-Errata"]
    assert old.anomalies < old.chip_anomalies
    assert nordic_freshness.compare(old, page("840", sorted(old.chip_anomalies))) == []


def test_added_and_removed_anomalies_are_listed(docs):
    c = docs["nRF52840-Rev3-Errata"]
    listed = sorted(c.anomalies)
    dropped = listed.pop()
    problems = nordic_freshness.compare(c, page("840", listed + [9999]))
    assert problems == [
        "anomalies on the page with no record: 9999",
        f"records whose anomaly the page no longer lists: {dropped}",
    ]


def test_page_without_anomaly_links_is_an_error(docs):
    with pytest.raises(ValueError, match="links no anomaly_840_NN.html"):
        nordic_freshness.compare(docs["nRF52840-Rev3-Errata"], "<html></html>")


def test_main_with_saved_page(tmp_path, docs, capsys):
    c = docs["nRF52805-Rev2-Errata"]
    path = tmp_path / "err_805.html"
    path.write_text(page("805", sorted(c.anomalies)), encoding="utf-8")
    argv = ["--only", c.document_id, "--html", f"{c.document_id}={path}"]
    assert nordic_freshness.main(argv) == 0
    assert "nRF52805-Rev2-Errata: current" in capsys.readouterr().out
