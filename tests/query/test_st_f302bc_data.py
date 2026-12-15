"""Checks on the STM32F302xB/C data from ST ES0231 Rev 6 (data/st/stm32f3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0231_FILE = DATA_DIR / "st" / "stm32f3" / "errata-es0231.yaml"

pytestmark = pytest.mark.skipif(not ES0231_FILE.is_file(), reason="ES0231 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0231_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0231"]
    assert len(recs) == 36
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("6", "2022-03-24")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f3-302bc-")
        assert list(r.part_numbers) == ["STM32F302xB", "STM32F302xC"]
        if r.source.section == "2.2.2":
            assert list(r.affected_silicon_revisions) == ["Z"]
            assert r.fixed_in_revision == "Y"
        else:
            assert list(r.affected_silicon_revisions) == ["Z", "Y", "1"]
            assert r.fixed_in_revision is None
    arm = {r.vendor_ref for r in recs if r.vendor_ref}
    assert arm == {"Arm 752770", "Arm 776924"}


def test_rev_ids(real):
    chip = real.find_chip("STM32F302CC")
    assert list(chip.part_numbers) == ["STM32F302xB", "STM32F302xC"]
    assert [r.name for r in chip.revisions] == ["Z", "Y", "1"]
    assert resolve_revision(real, chip, "0x1001").name == "Z"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1003")


def test_sram_erratum_only_on_rev_z(real):
    tools = make_core_tools(real)
    z = tools["get_errata"](chip="STM32F302VC", peripheral="ram", silicon_revision="Z")
    y = tools["get_errata"](chip="STM32F302VC", peripheral="ram", silicon_revision="Y")
    zid = {e["id"] for e in z["errata"]}
    yid = {e["id"] for e in y["errata"]}
    assert "st-stm32f3-302bc-sram-read-after-write-16k-offset" in zid
    assert zid - yid == {"st-stm32f3-302bc-sram-read-after-write-16k-offset"}
