"""Checks on the TM4C129x data from TI SPMZ850 (data/ti/tm4c129)."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SPMZ850_FILE = DATA_DIR / "ti" / "tm4c129" / "errata-spmz850.yaml"

pytestmark = pytest.mark.skipif(
    not SPMZ850_FILE.is_file(), reason="SPMZ850 data absent"
)

# "Revision(s) Affected" lines of SPMZ850G for the advisories that do not
# affect all three revisions.
REV1_ONLY = {
    "ADC#15", "CRC#01", "ETH#01", "GPIO#03", "GPTM#12", "GPTM#14", "GPTM#17",
    "HIB#12", "HIB#13", "HIB#15", "HIB#17", "MEM#09", "ONEWIRE#01",
    "PWM#01", "PWM#02", "PWM#03", "SSI#04", "SYSCTL#09", "SYSCTL#12",
    "SYSCTL#13", "SYSCTL#14", "SYSCTL#15", "USB#02", "USB#03",
}  # fmt: skip
REV12 = {"ADC#16", "MEM#03", "MEM#12", "MEM#13", "SYSCTL#16"}
REV2_ONLY = {"ELEC#03"}
REV3_ONLY = {"MEM#07", "MEM#11"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_spmz850_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SPMZ850"]
    assert len(recs) == 83
    refs = {r.vendor_ref: r for r in recs}
    assert len(refs) == 83
    # The sheet prints only "Revised March 2017": a month-only date (v0.4).
    assert {(r.source.document_revision, r.source.date) for r in recs} == {
        ("G", "2017-03")
    }
    assert {r.source.date_precision for r in recs} == {"month"}
    for ref, rec in refs.items():
        assert rec.id.startswith("ti-tm4c129-"), ref
        assert rec.source.section == ref
        assert not rec.unverified_fields, ref
        revs = list(rec.affected_silicon_revisions)
        if ref in REV1_ONLY:
            assert revs == ["1"], ref
            assert rec.fixed_in_revision == "2", ref
        elif ref in REV12:
            assert revs == ["1", "2"], ref
            assert rec.fixed_in_revision == "3", ref
        elif ref in REV2_ONLY:
            assert revs == ["2"], ref
            assert rec.fixed_in_revision == "3", ref
        elif ref in REV3_ONLY:
            assert revs == ["3"], ref
            assert rec.fixed_in_revision is None, ref
        else:
            assert revs == ["1", "2", "3"], ref
            assert rec.fixed_in_revision is None, ref


def test_tm4c129_chip_and_revisions(real):
    chip = real.find_chip("TM4C129ENCPDT")
    assert list(chip.part_numbers) == ["TM4C129x"]
    assert real.find_chip("TM4C1294NCPDT").key == chip.key
    assert [r.name for r in chip.revisions] == ["1", "2", "3"]
    assert real.resolve_revision(chip, "0.0").name == "1"
    assert real.resolve_revision(chip, "0.2").name == "3"


def test_tm4c123_and_tm4c129_stay_apart(real):
    assert real.find_chip("TM4C123GH6PM").key != real.find_chip("TM4C1294NCPDT").key


def test_revision_filter_on_eeprom_advisories(real):
    tools = make_query_tools(real)

    def refs(rev):
        got = tools["check_before_coding"](
            chip="TM4C1294NCPDT", peripheral="flash", silicon_revision=rev
        )
        return {e["vendor_ref"] for e in got["errata"]}

    assert {"MEM#03", "MEM#13"} <= refs("2")
    assert "MEM#07" not in refs("2")
    assert "MEM#07" in refs("3")
    assert not {"MEM#03", "MEM#13"} & refs("3")


def test_tivaware_handles_clock_set_advisories(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](chip="TM4C1294NCPDT", peripheral="clock")
    sysctl22 = next(e for e in got["errata"] if e["vendor_ref"] == "SYSCTL#22")
    handled = sysctl22["workaround"]["handled_by"]
    assert handled[0]["component"] == "tivaware"
    assert handled[0]["since"] == "2.1.3"


def test_onewire_peripheral_is_known(real):
    tools = make_query_tools(real)
    got = tools["check_before_coding"](chip="TM4C1294NCPDT", peripheral="one_wire")
    assert {e["vendor_ref"] for e in got["errata"]} >= {"ONEWIRE#01"}
