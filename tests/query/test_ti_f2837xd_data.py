"""Checks on the TMS320F2837xD data from TI SPRZ412 (data/ti/f2837xd)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SPRZ412_FILE = DATA_DIR / "ti" / "f2837xd" / "errata-sprz412.yaml"

pytestmark = pytest.mark.skipif(
    not SPRZ412_FILE.is_file(), reason="SPRZ412 data absent"
)

# Table 1-2 of SPRZ412N: advisories per chapter and the revisions they affect.
SECTIONS = {
    "3.2": (38, ["0", "A", "B", "C"]),
    "4.2": (9, None),
    "5.2": (11, ["0", "A"]),
    "6.2": (1, ["0"]),
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def recs(real):
    return [r for r in real.records if r.source.document_id == "SPRZ412"]


def test_sprz412_is_complete(recs):
    assert len(recs) == 59
    assert len({r.id for r in recs}) == 59
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("N", "2024-05-15")
    }
    for section, (count, revs) in SECTIONS.items():
        got = [r for r in recs if r.source.section == section]
        assert len(got) == count, section
        for r in got:
            assert r.id.startswith("ti-f2837xd-"), r.id
            assert r.vendor_ref is None, r.id
            assert not r.unverified_fields, r.id
            if revs:
                assert list(r.affected_silicon_revisions) == revs, r.id
    order = ["0", "A", "B", "C"]
    for r in recs:
        last = order.index(r.affected_silicon_revisions[-1])
        assert r.fixed_in_revision == (order[last + 1] if last < 3 else None), r.id


def test_revision_b_only_advisory(recs):
    (x1,) = [r for r in recs if r.id == "ti-f2837xd-rom-boot-device-hang-during-boot"]
    assert list(x1.affected_silicon_revisions) == ["B"]
    assert x1.fixed_in_revision == "C"


def test_f2837xd_chip_and_revid(real):
    chip = real.find_chip("TMS320F28379D")
    assert real.find_chip("TMS320F28377D-Q1").key == chip.key
    assert [r.name for r in chip.revisions] == ["0", "A", "B", "C"]
    assert real.resolve_revision(chip, "0x0003").name == "C"
    assert real.resolve_revision(chip, "0x0002").name == "B"
    # Revisions 0 and A share REVID 0x0000; the value alone names neither.
    assert real.resolve_revision(chip, "0x0000") is None
    assert {r.name for r in real.revisions_for_id_value(chip, "0x0000")} == {"0", "A"}


def test_revision_c_sdfm_errata_by_synonym(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="TMS320F28379D", peripheral="sdfm", silicon_revision="C"
    )
    ids = {e["id"] for e in got["errata"]}
    assert "ti-f2837xd-dfsdm-sdfm-manchester-mode-2-does" in ids
    assert len(ids) == 7
    old = tools["check_before_coding"](
        chip="TMS320F28379D", peripheral="adc", silicon_revision="0"
    )
    assert "ti-f2837xd-adc-linearity-performance" in {e["id"] for e in old["errata"]}
    new = tools["check_before_coding"](
        chip="TMS320F28379D", peripheral="adc", silicon_revision="C"
    )
    assert "ti-f2837xd-adc-linearity-performance" not in {
        e["id"] for e in new["errata"]
    }
