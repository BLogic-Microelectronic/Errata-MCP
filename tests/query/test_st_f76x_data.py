"""Checks on the STM32F76xxx/F77xxx data from ST ES0334 Rev 9 (data/st/stm32f7)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcu_errata_mcp.core import SharedRevisionValueError, load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ES0334_FILE = DATA_DIR / "st" / "stm32f7" / "errata-es0334.yaml"
PARTS = [
    "STM32F765xx",
    "STM32F767xx",
    "STM32F768Ax",
    "STM32F769xx",
    "STM32F777xx",
    "STM32F778Ax",
    "STM32F779xx",
]
A_ONLY = {"2.2.3", "2.2.4", "2.21.6"}
DOC_ERRATA = {
    "2.3.2",
    "2.9.1",
    "2.9.2",
    "2.10.4",
    "2.12.5",
    "2.13.2",
    "2.15.4",
    "2.16.1",
}

pytestmark = pytest.mark.skipif(not ES0334_FILE.is_file(), reason="ES0334 data absent")


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_es0334_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "ES0334"]
    assert len(recs) == 65
    sections = [r.source.section for r in recs]
    assert len(set(sections)) == len(sections)
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)
    assert not DOC_ERRATA & set(sections)
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("9", "2022-12-14")
    }
    for r in recs:
        assert r.id.startswith("st-stm32f7-76x-")
        assert list(r.part_numbers) == PARTS
        if r.source.section in A_ONLY:
            assert list(r.affected_silicon_revisions) == ["A"]
            assert r.fixed_in_revision == "Z"
        else:
            assert list(r.affected_silicon_revisions) == ["A", "Z", "1"]
            assert r.fixed_in_revision is None
    assert {r.vendor_ref for r in recs if r.vendor_ref} == {"Arm 1259864"}


@pytest.mark.parametrize(
    "part", ["STM32F767ZI", "STM32F769NI", "STM32F768AI", "STM32F779BI"]
)
def test_parts_find_the_map(real, part):
    chip = real.find_chip(part)
    assert list(chip.part_numbers) == PARTS
    assert [r.name for r in chip.revisions] == ["A", "Z", "1"]


def test_rev_ids(real):
    chip = real.find_chip("STM32F767ZI")
    assert resolve_revision(real, chip, "0x1000").name == "A"
    with pytest.raises(SharedRevisionValueError):
        resolve_revision(real, chip, "0x1001")


def test_dtcm_sleep_erratum_only_on_rev_a(real):
    tools = make_core_tools(real)
    a = tools["get_errata"](chip="STM32F767ZI", peripheral="ram", silicon_revision="A")
    z = tools["get_errata"](chip="STM32F767ZI", peripheral="ram", silicon_revision="Z")
    aid = {e["id"] for e in a["errata"]}
    zid = {e["id"] for e in z["errata"]}
    assert "st-stm32f7-76x-dtcm-not-readable-in-sleep" in aid
    assert "st-stm32f7-76x-dtcm-not-readable-in-sleep" not in zid


def test_jpeg_records_are_found(real):
    tools = make_core_tools(real)
    res = tools["get_errata"](chip="STM32F769NI", peripheral="jpeg")
    assert res["count"] == 3
