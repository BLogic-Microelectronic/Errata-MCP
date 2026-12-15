"""The shipped RP2040 data (reference-only, from the RP2040 Datasheet Appendix B)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "raspberrypi" / "rp2040").is_dir(), reason="shipped data not present"
)

ALL = ["B0", "B1", "B2"]
# Erratum: (appendix section, affected revisions, fixed in), from Appendix B of
# the RP2040 Datasheet, Release 13.
EXPECTED = {
    1: ("B.6.1", ALL, None),
    2: ("B.5.1", ["B0", "B1"], "B2"),
    3: ("B.5.2", ALL, None),
    4: ("B.5.3", ALL, None),
    5: ("B.5.4", ["B0", "B1"], "B2"),
    6: ("B.4.1", ["B0", "B1"], "B2"),
    7: ("B.2.1", ALL, None),
    8: ("B.7.1", ALL, None),
    9: ("B.1.1", ALL, None),
    10: ("B.2.2", ALL, None),
    11: ("B.4.2", ALL, None),
    12: ("B.3.1", ALL, None),
    13: ("B.3.2", ALL, None),
    14: ("B.1.2", ALL, None),
    15: ("B.5.5", ALL, None),
    16: ("B.5.6", ALL, None),
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def rp2040(dataset):
    return [r for r in dataset.records if r.vendor == "raspberrypi" and r.family == "rp2040"]


def test_every_erratum_once_with_its_facts(dataset):
    got = {}
    for r in rp2040(dataset):
        n = int(r.vendor_ref.removeprefix("RP2040-E"))
        assert n not in got
        got[n] = (
            r.source.section.removeprefix("Appendix "),
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED


def test_records_are_reference_only_and_cite_the_datasheet(dataset):
    for r in rp2040(dataset):
        assert r.reference_only
        assert list(r.part_numbers) == ["RP2040"]
        assert r.source.document_id == "RP-008371-DS"
        assert r.source.document_revision == "Release 13"
        assert str(r.source.date) == "2026-11-19"
        assert r.source.url == "https://pip.raspberrypi.com/documents/RP-008371-DS"
        assert not r.unverified_fields


@pytest.mark.parametrize(
    "revision,name,count",
    [("B0", "B0", 16), ("RP2040B1", "B1", 16), ("3", "B2", 13), ("RP2-B2", "B2", 13)],
)
def test_revision_readings(dataset, revision, name, count):
    out = make_core_tools(dataset)["get_errata"](chip="RP2040", silicon_revision=revision)
    assert out["silicon_revision"] == name
    assert out["count"] == count


def test_usb_errata_for_b2(dataset):
    out = make_core_tools(dataset)["get_errata"](
        chip="RP2040", silicon_revision="B2", peripheral="usb_otg"
    )
    assert {e["id"] for e in out["errata"]} == {
        "raspberrypi-rp2040-usbotg-e3",
        "raspberrypi-rp2040-usbotg-e4",
        "raspberrypi-rp2040-usbotg-e15",
        "raspberrypi-rp2040-usbotg-e16",
    }
