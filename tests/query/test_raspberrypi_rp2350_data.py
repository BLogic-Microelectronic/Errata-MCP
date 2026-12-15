"""The shipped RP2350 data (reference-only, from the RP2350 Datasheet Appendix D)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "raspberrypi" / "rp2350").is_dir(), reason="shipped data not present"
)

ALL = ["A2", "A3", "A4"]
A2 = ["A2"]
A23 = ["A2", "A3"]
# Erratum: (appendix section, affected steppings, fixed in), from Appendix D of
# the RP2350 Datasheet, Release 9.
EXPECTED = {
    1: ("D.9.1", ALL, None),
    2: ("D.9.2", ALL, None),
    3: ("D.1.1", A2, "A3"),
    4: ("D.6.1", ALL, None),
    5: ("D.4.1", ALL, None),
    6: ("D.6.2", ALL, None),
    7: ("D.6.3", ALL, None),
    8: ("D.4.2", ALL, None),
    9: ("D.5.1", A2, "A3"),
    10: ("D.2.1", A2, "A3"),
    11: ("D.10.1", ALL, None),
    12: ("D.11.1", ALL, None),
    13: ("D.2.2", A2, "A3"),
    14: ("D.2.3", A2, "A3"),
    15: ("D.2.4", A2, "A3"),
    16: ("D.7.1", A2, "A3"),
    17: ("D.7.2", ALL, None),
    18: ("D.2.5", A23, "A4"),
    19: ("D.2.6", A2, "A3"),
    20: ("D.2.7", A2, "A3"),
    21: ("D.2.8", A2, "A3"),
    22: ("D.2.9", A2, "A3"),
    23: ("D.2.10", A2, "A3"),
    24: ("D.2.11", A23, "A4"),
    25: ("D.2.12", A23, "A4"),
    26: ("D.8.1", ALL, None),
    27: ("D.3.1", ALL, None),
    28: ("D.7.3", ALL, None),
    29: ("D.6.4", ALL, None),
    30: ("D.2.13", ALL, None),
    31: ("D.6.5", ALL, None),
}
PARTS = ["RP2350A", "RP2350B", "RP2354A", "RP2354B"]


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


def rp2350(dataset):
    return [r for r in dataset.records if r.vendor == "raspberrypi" and r.family == "rp2350"]


def test_every_erratum_once_with_its_facts(dataset):
    got = {}
    for r in rp2350(dataset):
        n = int(r.vendor_ref.removeprefix("RP2350-E"))
        assert n not in got
        got[n] = (
            r.source.section.removeprefix("Appendix "),
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED


def test_records_are_reference_only_and_cite_the_datasheet(dataset):
    for r in rp2350(dataset):
        assert r.reference_only
        expected_parts = ["RP2350A", "RP2354A"] if r.vendor_ref == "RP2350-E3" else PARTS
        assert list(r.part_numbers) == expected_parts
        assert r.source.document_id == "RP-008373-DS"
        assert r.source.document_revision == "Release 9"
        assert str(r.source.date) == "2026-11-19"
        assert r.source.url == "https://pip.raspberrypi.com/documents/RP-008373-DS"
        assert not r.unverified_fields


@pytest.mark.parametrize(
    "chip,revision,name,count",
    [
        ("RP2350A", "A2", "A2", 31),
        ("RP2350B", "0x2", "A2", 30),
        ("RP2350A", "RP2350A0A3", "A3", 19),
        ("RP2354B", "A3", "A3", 19),
        ("RP2350B", "RP2350B0A4", "A4", 16),
    ],
)
def test_revision_readings(tools, chip, revision, name, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["silicon_revision"] == name
    assert out["count"] == count


def test_shared_chip_id_value_asks_for_the_stepping(tools):
    with pytest.raises(ToolError, match="A3 and A4"):
        tools["get_errata"](chip="RP2350A", silicon_revision="0x3")


def test_qfn60_only_erratum(tools):
    def ids(chip):
        out = tools["get_errata"](chip=chip, silicon_revision="A2", peripheral="system")
        return {e["id"] for e in out["errata"]}

    assert "raspberrypi-rp2350-system-e3" in ids("RP2354A")
    assert "raspberrypi-rp2350-system-e3" not in ids("RP2354B")
