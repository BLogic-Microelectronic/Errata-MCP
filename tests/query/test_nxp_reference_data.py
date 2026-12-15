"""The shipped NXP data: reference-only records (schema v0.3).

LPC55S6x from errata sheet ES_LPC55S6x Rev. 2.8 and i.MX RT1170 from
IMXRT1170ACE Rev. 1.6. The records keep facts only; these tests check the ids
and revisions against the documents' tables and that every answer marks the
records as reference only.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp").is_dir(), reason="shipped data not present"
)

# ES_LPC55S6x Rev. 2.8: Table 1 (section 3) and Table 3 (section 5).
LPC_FIXED_IN_1B = {
    "ROM.1", "ROM.2", "ROM.3", "ROM.4", "CMP.1", "VDD.1", "USB.2", "ADC.2",
    "ADC.3", "GPIO.1", "I2S.1", "AES.1", "Powerquad.1", "Powerquad.2",
}  # fmt: skip
LPC_0A_ONLY_NO_FIX = {"ROM.6"}
LPC_1B_ONLY = {"ROM.10", "ROM.11", "ROM.12"}
LPC_BOTH = {
    "ROM.5", "USB.1", "USB.3", "USB.4", "ADC.1", "WAKEIO.1", "USB.5", "USB.6",
    "USB.7", "DM-AP.1", "VBAT_DCDC.1", "ROM.8", "ROM.9", "PLL.1", "ROM.13",
    "ISP.1", "ROM.7",
}  # fmt: skip

# IMXRT1170ACE Rev. 1.6, Table 3.
RT1170 = {
    "ERR051091", "ERR052412", "ERR050579", "ERR006939", "ERR006940", "ERR006941",
    "ERR009005", "ERR011573", "ERR050708", "ERR050539", "ERR052152", "ERR050458",
    "ERR052351", "ERR011377", "ERR051307", "ERR050643", "ERR003777", "ERR051315",
    "ERR050606", "ERR050607", "ERR051472", "ERR050634", "ERR050659", "ERR052365",
    "ERR050790", "ERR051322", "ERR050144", "ERR051122", "ERR050396", "ERR052147",
    "ERR051248",
}  # fmt: skip

TEXT_FIELDS = (
    "title",
    "description_summary",
    "trigger_conditions",
    "workaround",
    "detectability",
    "impact",
)


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def nxp(dataset, family):
    return {
        r.vendor_ref: r
        for r in dataset.records
        if r.vendor == "nxp" and r.family == family
    }


def test_lpc55s6x_ids_and_revisions(dataset):
    recs = nxp(dataset, "lpc55")
    assert set(recs) == LPC_FIXED_IN_1B | LPC_0A_ONLY_NO_FIX | LPC_1B_ONLY | LPC_BOTH
    assert len(recs) == 35
    for ref in LPC_FIXED_IN_1B:
        assert recs[ref].affected_silicon_revisions == ("0A",)
        assert recs[ref].fixed_in_revision == "1B"
    for ref in LPC_0A_ONLY_NO_FIX:
        assert recs[ref].affected_silicon_revisions == ("0A",)
        assert recs[ref].fixed_in_revision is None
    for ref in LPC_1B_ONLY:
        assert recs[ref].affected_silicon_revisions == ("1B",)
    for ref in LPC_BOTH:
        assert recs[ref].affected_silicon_revisions == ("0A", "1B")
        assert recs[ref].fixed_in_revision is None
    assert recs["CMP.1"].unverified_fields == ("fixed_in_revision",)
    assert {r.source.document_id for r in recs.values()} == {"ES_LPC55S6x"}
    assert {r.source.date for r in recs.values()} == {"2023-12-19"}


def test_rt1170_ids(dataset):
    recs = {
        ref: r
        for ref, r in nxp(dataset, "imxrt").items()
        if r.source.document_id == "IMXRT1170ACE"
    }
    assert set(recs) == RT1170
    for r in recs.values():
        assert r.affected_silicon_revisions == ("A",)
        assert r.fixed_in_revision is None
        assert r.source.section == r.vendor_ref
        assert "part_numbers" in r.unverified_fields
    assert {r.source.date for r in recs.values()} == {"2024-10-24"}


def test_every_nxp_record_is_reference_only(dataset):
    recs = [r for r in dataset.records if r.vendor == "nxp"]
    assert len(recs) == 1170  # LPC55S6x 35, i.MX RT1170 31, LPC176x 18, LPC177x/8x 16,
    # LPC43x0 28, LPC18x0 28, LPC84x 1, LPC804 2, MCX A17x 9, MCX A15x/A14x 15,
    # MCX N 1P02G 33, Kinetis K 1N83J 34, i.MX RT1060 A 22 and B 20,
    # LPC1110/11/12/14 5, LPC111x 6, LPC111xLV 1, LPC112x 5, LPC11Axx 4,
    # LPC11Cxx 6, LPC185x/3x/2x/1x flash 22, LPC435x/3x/2x/1x flash 22,
    # LPC436x 13, LPC43Sx0 24, LPC802 2, LPC81xM 7, LPC82x 6, LPC83x 5,
    # LPC5410x 7, LPC5411x 15, LPC540xx 18, LPC54018JxM 7, LPC546xx 30, LPC51U68 14,
    # LPC11D14 5, LPC11E1x 4, LPC11E3x 3, LPC11E6x 2, LPC11U1x 8, LPC11U2x 6,
    # LPC11U3x 6, LPC11U6x 7, LPC122x 4, LPC1311/13 4, LPC131x/4x 6, LPC134x 8,
    # LPC15xx 7, LPC175x 20, LPC407x/8x 4,
    # LPC55S0x 7, LPC55S1x 13, LPC55S2x 19, LPC55S3x 6, LPC553x 7,
    # LPC214x 15, LPC2378/88 25, LPC2468 24, LPC2138 19, LPC3250 12,
    # LPC2377 10, LPC2387 25, LPC2458 9, LPC2460 11, LPC2420 8, LPC3240 11,
    # LPC3230 11, LPC2131 19, LPC2136 19, LPC2102 11, LPC2103 11, LPC2104 10,
    # LPC2210 25, LPC2220 7, LPC2132 19, LPC2114/24 24, LPC2194 31,
    # LPC2364/66/68 23, LPC2470/78 9, LPC2109/19/29 31, LPC2292/94 31
    # LPC2212/14 24, LPC3220 10, LPC2365/67 10, LPC2361 9, LPC2362 10
    assert all(r.reference_only for r in recs)


def test_data_files_hold_no_text_fields():
    for path in sorted((DATA_DIR / "nxp").glob("*/errata-*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        # 0.4 where the sheet prints only a month or no date (P21).
        assert doc["schema_version"] in ("0.3", "0.4")
        for rec in doc["records"]:
            assert rec["reference_only"] is True
            assert not set(TEXT_FIELDS) & set(rec), (path.name, rec["id"])


def test_lpc55s69_revision_1b_lists_only_its_errata(dataset):
    out = make_core_tools(dataset)["get_errata"](chip="LPC55S69", silicon_revision="1B")
    refs = {dataset.get_record(e["id"]).vendor_ref for e in out["errata"]}
    assert refs == LPC_BOTH | LPC_1B_ONLY
    assert all(e["reference_only"] for e in out["errata"])
    assert any("reference_only" in n for n in out["notes"])


def test_check_before_coding_points_to_the_source(dataset):
    out = make_query_tools(dataset)["check_before_coding"](
        chip="MIMXRT1176", peripheral="spi"
    )
    assert {e["vendor_ref"] for e in out["errata"]} == {
        "ERR050606",
        "ERR050607",
        "ERR051472",
    }
    for e in out["errata"]:
        assert e["reference_only"] is True
        assert e["workaround"] == {"status": "not_summarized"}
        assert e["source_url"] == "https://www.nxp.com/docs/en/errata/IMXRT1170ACE.pdf"
    assert any("reference_only" in n for n in out["notes"])


def test_search_by_nxp_erratum_number(dataset):
    out = make_query_tools(dataset)["search_errata"](query="ERR052351")
    assert out["results"][0]["vendor_ref"] == "ERR052351"
    assert out["results"][0]["reference_only"] is True
