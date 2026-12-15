"""Checks on the real ST data shipped in data/st/ (not the test fixtures).

These guard the facts that the ES0182 import must keep: the record count, the
source revision every record cites, the revision map, and the Ethernet errata
that only STM32F407xx parts carry. They are skipped when data/st is absent, for
example in a trimmed checkout.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from mcu_errata_mcp.core import load_dataset

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ST_DIR = DATA_DIR / "st" / "stm32f4"

pytestmark = pytest.mark.skipif(
    not ST_DIR.is_dir(), reason="data/st/stm32f4 not present"
)

ES0182_REVISION = "19"
ES0182_DATE = "2026-07-17"
ES0182_RECORDS = 91  # limitations listed in ES0182 Rev 19, Table 3


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def es0182(real):
    return [r for r in real.records if r.source.document_id == "ES0182"]


@pytest.fixture(scope="module")
def f4(real):
    return real.find_chip("STM32F407VG")


def test_part_numbers_resolve_to_the_stm32f4_map(real, f4):
    assert (f4.vendor, f4.family) == ("st", "stm32f4")
    assert real.find_chip("STM32F405RG").key == f4.key


@pytest.mark.parametrize(
    ("rev_id", "name"),
    [("0x1000", "A"), ("0x1001", "Z"), ("0x1003", "1"), ("0x1007", "2")],
)
def test_rev_id_resolves(real, f4, rev_id, name):
    rev = real.resolve_revision(f4, rev_id)
    assert rev is not None and rev.name == name


@pytest.mark.parametrize(
    ("rev_id", "names"), [("0x100F", ["Y", "4"]), ("0x101F", ["5", "6"])]
)
def test_shared_rev_ids_from_table_2(real, f4, rev_id, names):
    # ES0182 Rev 19 Table 2: merged REV_ID cells for Y/4 and 5/6.
    assert [r.name for r in real.revisions_for_id_value(f4, rev_id)] == names
    assert real.resolve_revision(f4, rev_id) is None


def test_every_revision_has_a_rev_id(f4):
    assert all(r.id_value for r in f4.revisions)
    assert "revisions" not in f4.revision_map.unverified_fields


def test_revisions_are_oldest_first(f4):
    assert [r.name for r in f4.revisions] == ["A", "Z", "1", "2", "Y", "4", "5", "6"]


def test_es0182_is_complete(es0182):
    assert len(es0182) == ES0182_RECORDS
    sections = [r.source.section for r in es0182]
    assert len(set(sections)) == len(sections), "two records cite the same section"
    assert all(re.fullmatch(r"2\.\d+\.\d+", s) for s in sections)


def test_es0182_records_cite_the_same_document_revision(es0182):
    for r in es0182:
        assert r.source.document_revision == ES0182_REVISION, r.id
        assert r.source.date == ES0182_DATE, r.id
        assert r.source.url.startswith("https://www.st.com/"), r.id


def test_ethernet_errata_are_stm32f407_only(real, es0182):
    eth = [r for r in es0182 if r.peripheral == "ethernet"]
    assert eth, "no Ethernet errata found"
    assert all(r.part_numbers == ("STM32F407xx", "STM32F417xx") for r in eth)
    f405 = real.find_chip("STM32F405RG")
    assert all(r.part_numbers != ("STM32F405xx",) for r in real.records_for_chip(f405))


def test_stm32f415_417_share_the_es0182_group(real, es0182):
    f417 = real.find_chip("STM32F417IG")
    assert f417 is not None and f417.key == real.find_chip("STM32F407VG").key
    assert list(f417.part_numbers) == [
        "STM32F405xx",
        "STM32F407xx",
        "STM32F415xx",
        "STM32F417xx",
    ]
    for r in es0182:
        if r.peripheral != "ethernet":
            assert (
                "STM32F415xx" in r.part_numbers and "STM32F417xx" in r.part_numbers
            ), r.id


def test_every_affected_revision_is_in_the_map(f4, es0182):
    names = {r.name for r in f4.revisions}
    for r in es0182:
        listed = set(r.affected_silicon_revisions) | set(r.partially_affected_revisions)
        assert listed <= names, (r.id, listed - names)
        if r.fixed_in_revision is not None:
            assert r.fixed_in_revision in names, r.id
