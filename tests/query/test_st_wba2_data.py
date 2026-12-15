"""Checks on the STM32WBA2xxx data from ST ES0673 Rev 5 (data/st/stm32wba)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0673_FILE = DATA_DIR / "st" / "stm32wba" / "errata-es0673.yaml"

pytestmark = pytest.mark.skipif(not ES0673_FILE.is_file(), reason="ES0673 data absent")

PARTS = ["STM32WBA23KE", "STM32WBA23CE", "STM32WBA25HE", "STM32WBA25CE"]
SECTIONS = [
    "2.1.1",
    *(f"2.2.{i}" for i in range(1, 7)),
    "2.3.1",
    "2.4.1",
    "2.5.1",
    "2.5.2",
    "2.5.3",
    "2.6.1",
    "2.6.2",
    "2.7.1",
    "2.7.2",
    "2.8.1",
    "2.8.2",
    "2.8.3",
    "2.9.1",
    "2.10.1",
    "2.11.1",
]


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0673_is_complete(real):
    recs = {
        r.source.section: r for r in real.records if r.source.document_id == "ES0673"
    }
    assert sorted(recs) == sorted(SECTIONS)
    # The documentation erratum has no record.
    assert "2.3.2" not in recs
    for sec, r in recs.items():
        assert r.id.startswith("st-stm32wba-2-")
        assert r.family == "stm32wba"
        assert list(r.part_numbers) == PARTS
        assert list(r.affected_silicon_revisions) == ["A"]
        assert r.fixed_in_revision is None
        assert (r.source.document_revision, str(r.source.date)) == ("5", "2026-11-03")
        if sec == "2.2.1":
            assert set(r.unverified_fields) == {
                "affected_silicon_revisions",
                "workaround",
            }
        else:
            assert not r.unverified_fields


def test_chip_and_revision(real):
    chip = real.find_chip("STM32WBA25CE")
    assert list(chip.part_numbers) == PARTS
    assert [(r.name, r.id_value) for r in chip.revisions] == [("A", "0x1000")]
    tools = make_core_tools(real)
    out = tools["get_errata"](chip="STM32WBA23KE", silicon_revision="A")["errata"]
    assert "st-stm32wba-2-nsbootadd1-bootloader-inaccessible" in {e["id"] for e in out}
