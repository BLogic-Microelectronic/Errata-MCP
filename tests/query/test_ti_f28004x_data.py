"""Checks on the TMS320F28004x data from TI SPRZ439 (data/ti/f28004x)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SPRZ439_FILE = DATA_DIR / "ti" / "f28004x" / "errata-sprz439.yaml"

pytestmark = pytest.mark.skipif(
    not SPRZ439_FILE.is_file(), reason="SPRZ439 data absent"
)

ORDER = ["0", "A", "B", "D"]

# Table 1-2 of SPRZ439I: advisories per chapter. Revision B has none of its own.
SECTIONS = {"3.2": 35, "5.2": 6, "6.2": 3}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def recs(real):
    return [r for r in real.records if r.source.document_id == "SPRZ439"]


def test_sprz439_is_complete(recs):
    assert len(recs) == 44
    assert len({r.id for r in recs}) == 44
    assert {(r.source.document_revision, str(r.source.date)) for r in recs} == {
        ("I", "2026-08-31")
    }
    for section, count in SECTIONS.items():
        got = [r for r in recs if r.source.section == section]
        assert len(got) == count, section
    for r in recs:
        assert r.id.startswith("ti-f28004x-"), r.id
        assert r.vendor_ref is None, r.id
        assert not r.unverified_fields, r.id
        revs = list(r.affected_silicon_revisions)
        if r.source.section == "3.2":
            assert revs == ORDER, r.id
        elif r.source.section == "5.2":
            assert revs in (["0", "A"], ["A"]), r.id
        else:
            assert revs == ["0"], r.id
        last = ORDER.index(revs[-1])
        assert r.fixed_in_revision == (ORDER[last + 1] if last < 3 else None), r.id


def test_revision_a_only_advisories(recs):
    a_only = {r.id for r in recs if list(r.affected_silicon_revisions) == ["A"]}
    assert a_only == {
        "ti-f28004x-system-revid-some-tmx-revision-devices",
        "ti-f28004x-gpio-parasitic-path-vss-maximum-vih",
    }


def test_f28004x_chip_and_revid(real):
    chip = real.find_chip("TMS320F280049C")
    assert real.find_chip("TMS320F280040C-Q1").key == chip.key
    assert [r.name for r in chip.revisions] == ORDER
    assert real.resolve_revision(chip, "0x00000004").name == "D"
    assert real.resolve_revision(chip, "0x00000001").name == "A"
    assert real.resolve_revision(chip, "0x00000000").name == "0"


def test_revision_d_queries(real):
    tools = make_query_tools(real)
    fsi = tools["check_before_coding"](
        chip="TMS320F280049", peripheral="fsi", silicon_revision="D"
    )
    assert {e["id"] for e in fsi["errata"]} == {
        "ti-f28004x-fsi-rx-fifo-spurious-overrun"
    }
    lin = tools["check_before_coding"](
        chip="TMS320F280049", peripheral="lin", silicon_revision="D"
    )
    assert "ti-f28004x-usart-lin-inconsistent-sync-field-error" in {
        e["id"] for e in lin["errata"]
    }
    pga_a = tools["check_before_coding"](
        chip="TMS320F280049", peripheral="pga", silicon_revision="A"
    )
    assert "ti-f28004x-opamp-pga-output-filter-path-not-supported" in {
        e["id"] for e in pga_a["errata"]
    }
    pga_d = tools["check_before_coding"](
        chip="TMS320F280049", peripheral="pga", silicon_revision="D"
    )
    assert not pga_d["errata"]
