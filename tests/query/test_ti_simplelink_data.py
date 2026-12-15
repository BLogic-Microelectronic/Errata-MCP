"""Checks on the CC1352R (SWRZ077) and CC2652R (SWRZ080) data in data/ti."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
FILES = [
    DATA_DIR / "ti" / "cc1352r" / "errata-swrz077.yaml",
    DATA_DIR / "ti" / "cc2652r" / "errata-swrz080.yaml",
]

pytestmark = pytest.mark.skipif(
    not all(f.is_file() for f in FILES), reason="SimpleLink data absent"
)

SHARED = {
    "Power_03",
    "PKA_01",
    "PKA_02",
    "I2C_01",
    "I2S_01",
    "CPU_01",
    "CPU_02",
    "CPU_03",
    "CPU_Sys_01",
    "Sys_01",
    "SYSCTRL_01",
    "SRAM_01",
    "GPTM_01",
    "ADC_01",
    "ADC_02",
    "ADC_03",
    "ADC_04",
    "ADC_05",
}
DOCS = {
    "SWRZ077": ("C", "2020-12-02", ["E"], SHARED | {"Radio_01", "IOC_01"}),
    "SWRZ080": ("D", "2023-06-12", ["E", "F"], SHARED | {"Radio_03", "Sys_05"}),
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.mark.parametrize("doc", sorted(DOCS))
def test_simplelink_document_is_complete(real, doc):
    rev, date, revisions, refs = DOCS[doc]
    recs = [r for r in real.records if r.source.document_id == doc]
    assert len(recs) == 20
    assert {r.vendor_ref for r in recs} == refs
    for r in recs:
        assert (r.source.document_revision, str(r.source.date)) == (rev, date)
        assert r.source.section == r.vendor_ref
        assert list(r.affected_silicon_revisions) == revisions, r.id
        assert r.fixed_in_revision is None
        assert not r.unverified_fields, r.id


def test_simplelink_chips_and_revisions(real):
    cc1352 = real.find_chip("CC1352R1F3RGZ")
    assert [r.name for r in cc1352.revisions] == ["E"]
    cc2652 = real.find_chip("CC2652R1FRGZ")
    assert [r.name for r in cc2652.revisions] == ["E", "F"]
    for other in ("CC2652RB1FRGZ", "CC2652R7RGZ", "CC2652RSIP"):
        assert all(c.key != cc2652.key for c in real.find_chips(other))


def test_simplelink_queries(real):
    tools = make_query_tools(real)
    pka = tools["check_before_coding"](
        chip="CC2652R", peripheral="pka", silicon_revision="F"
    )
    assert {e["id"] for e in pka["errata"]} == {
        "ti-cc2652r-crypto-pka-01",
        "ti-cc2652r-crypto-pka-02",
        "ti-cc2652r-timer-gptm-01",  # tagged pka: GP timer writes while PKA runs
    }
    radio = tools["check_before_coding"](
        chip="CC1352R", peripheral="radio", silicon_revision="E"
    )
    assert {e["id"] for e in radio["errata"]} == {"ti-cc1352r-radio-radio-01"}
    reset = tools["check_before_coding"](
        chip="CC2652R", peripheral="reset", silicon_revision="E"
    )
    assert {e["id"] for e in reset["errata"]} == {
        "ti-cc2652r-reset-sys-05",
        "ti-cc2652r-reset-sysctrl-01",
    }
