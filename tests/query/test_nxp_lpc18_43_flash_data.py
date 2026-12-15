"""The shipped LPC18xx/LPC43xx flash-based and LPC43Sx0 data (reference-only).

From NXP errata sheets ES_LPC185X_3X_2X_1X_FLASH Rev. 6.8,
ES_LPC435X_3X_2X_1X_FLASH Rev. 6.8, ES_LPC436X_FLASH Rev. 2.3 and ES_LPC43SX0
Rev. 1.8: every entry of their summary tables, with the revisions each lists,
the fix the sections name (else the first later revision not listed) and the
section and contents-list page.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc43sx0").is_dir(), reason="shipped data not present"
)

E, D = ["-", "A", "B"], ["-"]
# ES_LPC185X_3X_2X_1X_FLASH and ES_LPC435X_3X_2X_1X_FLASH have the same tables.
FLASH = {
    "C_CAN.1": ("3.1", 5, D, "A"),
    "EEPROM.2": ("3.2", 6, E, None),
    "EMC.1": ("3.3", 7, D, "A"),
    "EMC.2": ("3.4", 8, E, None),
    "I2C.1": ("3.5", 9, E, None),
    "ISP.1": ("3.6", 10, D, "A"),
    "MCPWM.1": ("3.7", 11, D, "A"),
    "PMC.1": ("3.8", 12, D, "A"),
    "PMC.2": ("3.9", 13, D, "A"),
    "SRAM.1": ("3.10", 14, E, None),
    "USB.1": ("3.11", 15, E, None),
    "USB.2": ("3.12", 16, E, None),
    "USBROM.1": ("3.13", 17, E, None),
    "USBROM.2": ("3.14", 19, E, None),
    "USBROM.3": ("3.15", 21, E, None),
    "SD/MMC.1": ("3.16", 22, E, None),
    "RESET.1": ("3.17", 23, E, None),
    "RESET.2": ("3.18", 24, E, None),
    "RESET.3": ("3.19", 25, E, None),
    "OTP.1": ("3.20", 26, D, "A"),
    "RTC.1": ("3.21", 28, E, None),
    "IBAT.1": ("4.1", 29, D, "A"),
}
AB = ["A", "B"]
LPC436X = {
    "EMC.1": ("3.1", 5, AB, None),
    "I2C.1": ("3.2", 6, AB, None),
    "SRAM.1": ("3.3", 7, AB, None),
    "USB.1": ("3.4", 8, AB, None),
    "USB.2": ("3.5", 9, AB, None),
    "USBROM.1": ("3.6", 10, AB, None),
    "USBROM.2": ("3.7", 12, AB, None),
    "USBROM.3": ("3.8", 14, AB, None),
    "SD/MMC.1": ("3.9", 15, AB, None),
    "RESET.1": ("3.10", 16, AB, None),
    "RESET.2": ("3.11", 17, AB, None),
    "PMC.1": ("3.12", 18, AB, None),
    "RTC.1": ("3.13", 19, AB, None),
}
CDF = ["C", "D", "F"]
LPC43SX0 = {
    "AESROM.1": ("3.1", 5, CDF, None),
    "C_CAN.1": ("3.2", 6, CDF, None),
    "EMC.1": ("3.3", 7, CDF, None),
    "EMC.2": ("3.4", 8, CDF, None),
    "I2C.1": ("3.5", 9, CDF, None),
    "IAP.1": ("3.6", 10, CDF, None),
    "IDDA.1": ("3.7", 11, CDF, None),
    "ISP.1": ("3.8", 12, CDF, None),
    "ISP.2": ("3.9", 13, CDF, None),
    "MCPWM.1": ("3.10", 14, CDF, None),
    "OTP.1": ("3.11", 15, CDF, None),
    "OTP.2": ("3.12", 16, ["C"], "D"),
    "SRAM.1": ("3.13", 18, ["C"], "D"),
    "PMC.1": ("3.14", 20, CDF, None),
    "USB.1": ("3.15", 21, CDF, None),
    "USBROM.2": ("3.16", 22, CDF, None),
    "USBROM.3": ("3.17", 24, CDF, None),
    "USBROM.4": ("3.18", 26, CDF, None),
    "SD/MMC.1": ("3.19", 27, CDF, None),
    "RESET.1": ("3.20", 28, CDF, None),
    "RESET.2": ("3.21", 29, CDF, None),
    "RESET.3": ("3.22", 30, CDF, None),
    "RTC.1": ("3.23", 31, CDF, None),
    "IBAT.1": ("4.1", 32, CDF, None),
}
EXPECTED = {
    "lpc18flash": FLASH,
    "lpc43flash": FLASH,
    "lpc436x": LPC436X,
    "lpc43sx0": LPC43SX0,
}
# family: (document, revision, date, parts)
SOURCE = {
    "lpc18flash": (
        "ES_LPC185X_3X_2X_1X_FLASH", "6.8", "2019-09-24",
        ["LPC1857", "LPC1853", "LPC1837", "LPC1833", "LPC1827", "LPC1825", "LPC1823",
         "LPC1822", "LPC1817", "LPC1815", "LPC1813", "LPC1812"],
    ),
    "lpc43flash": (
        "ES_LPC435X_3X_2X_1X_FLASH", "6.8", "2019-09-24",
        ["LPC4357", "LPC4353", "LPC4337", "LPC4333", "LPC4327", "LPC4325", "LPC4323",
         "LPC4322", "LPC4317", "LPC4315", "LPC4313", "LPC4312"],
    ),
    "lpc436x": ("ES_LPC436X_FLASH", "2.3", "2019-09-24", ["LPC4367"]),
    "lpc43sx0": (
        "ES_LPC43SX0", "1.8", "2019-09-20", ["LPC43S70", "LPC43S50", "LPC43S30", "LPC43S20"]
    ),
}  # fmt: skip
# PMC.1 names revision '-', which the LPC436x sheet's Table 1 does not list.
UNVERIFIED = {("lpc436x", "PMC.1"): ("affected_silicon_revisions",)}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.mark.parametrize("family", sorted(EXPECTED))
def test_every_entry_once_with_its_facts(dataset, family):
    doc, rev, date, parts = SOURCE[family]
    got = {}
    for r in dataset.records:
        if r.vendor != "nxp" or r.family != family:
            continue
        assert r.vendor_ref not in got
        assert r.reference_only
        assert list(r.part_numbers) == parts
        assert tuple(r.unverified_fields) == UNVERIFIED.get((family, r.vendor_ref), ())
        assert r.source.document_id == doc
        assert r.source.document_revision == rev
        assert str(r.source.date) == date
        assert r.source.url == f"https://www.nxp.com/docs/en/errata/{doc}.pdf"
        got[r.vendor_ref] = (
            r.source.section,
            r.source.page,
            list(r.affected_silicon_revisions),
            r.fixed_in_revision,
        )
    assert got == EXPECTED[family]


@pytest.mark.parametrize(
    "chip,revision,count",
    [
        ("LPC1857FET256", "-", 22),
        ("LPC1837", "A", 14),
        ("LPC1812JBD144", "B", 14),
        ("LPC4357JBD208", "-", 22),
        ("LPC4322", "rev B", 14),
        ("LPC4367JET100", "A", 13),
        ("LPC43S70FET256", "C", 24),
        ("LPC43S20", "D", 22),
        ("LPC43S50FET180", "F", 22),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count


@pytest.mark.parametrize("chip", ["LPC1850", "LPC4350"])
def test_flashless_parts_stay_on_their_own_sheets(dataset, tools, chip):
    out = tools["get_errata"](chip=chip, silicon_revision="A")
    fams = {e["id"].split("-")[1] for e in out["errata"]}
    assert fams == {"lpc18x0" if chip == "LPC1850" else "lpc43x0"}
