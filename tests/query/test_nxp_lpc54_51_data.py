"""The shipped LPC5410x, LPC5411x, LPC540xx, LPC54018JxM, LPC546xx and LPC51U68 data.

Reference-only records from NXP errata sheets ES_LPC5410X Rev. 2.4,
ES_LPC5411X Rev. 1.9, ES_LPC540XX_LPC54S0XX Rev. 2.0, LPC54018JxM_LPC54S018JxM
Rev. 1.3, ES_LPC546XX Rev. 2.4 and ES_LPC51U68 Rev. 1.4: every entry of their
summary tables, with the revisions each lists, the fix the sections name (else
the first later revision not listed) and the section and contents-list page.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc546xx").is_dir(), reason="shipped data not present"
)

B, BC = ["1B"], ["1B", "1C"]
O, OB = ["0A"], ["0A", "1B"]
A = ["A"]
LPC5410X = {
    "RTC.1": ("3.1", 3, BC, None),
    "ISP.1": ("3.2", 4, BC, None),
    "Frequency.1": ("3.3", 4, B, "1C"),
    "POWER_API.1": ("3.4", 4, BC, None),
    "CRP.1": ("3.5", 5, BC, None),
    "IRC.1": ("3.6", 5, B, "1C"),
    "PLL.1": ("3.7", 6, BC, None),
}
LPC5411X = {
    "ISP.1": ("3.1", 3, A, None),
    "ISP.2": ("3.2", 4, A, None),
    "ADC.1": ("3.3", 4, A, None),
    "USB.1": ("3.4", 5, A, None),
    "I2S.1": ("3.5", 5, A, None),
    "I2S.2": ("3.6", 5, A, None),
    "I2S.3": ("3.7", 6, A, None),
    "I2C.1": ("3.8", 6, A, None),
    "USART.1": ("3.9", 7, A, None),
    "USART.2": ("3.10", 7, A, None),
    "CRP.1": ("3.11", 7, A, None),
    "USB_ROM.1": ("3.12", 8, A, None),
    "USB_ROM.2": ("3.13", 8, A, None),
    "PLL.1": ("3.14", 9, A, None),
    "VREFP.1": ("4.1", 9, A, None),
}
LPC540XX = {
    "ISP.1": ("3.1", 3, O, "1B"),
    "OTP.1": ("3.2", 4, O, "1B"),
    "OTP.2": ("3.3", 4, O, "1B"),
    "USB.1": ("3.4", 4, O, "1B"),
    "USB.2": ("3.5", 5, OB, None),
    "USB.3": ("3.6", 5, O, "1B"),
    "IOCON.1": ("3.7", 5, O, "1B"),
    "ROM.1": ("3.8", 6, O, "1B"),
    "ROM.2": ("3.9", 7, O, "1B"),
    "USB_ROM.1": ("3.10", 7, O, "1B"),
    "ADC.1": ("3.11", 8, OB, None),
    "SHA.1": ("3.12", 9, OB, None),
    "CONFIG.1": ("3.13", 9, B, None),
    "PART_ID.1": ("3.14", 10, B, None),
    "USB.4": ("3.15", 10, OB, None),
    "USB.5": ("3.16", 10, OB, None),
    "USB.6": ("3.17", 11, OB, None),
    "PLL.1": ("3.18", 11, OB, None),
}
LPC54018JXM = {
    "USB.2": ("3.1", 3, BC, None),
    "ADC.1": ("3.2", 3, BC, None),
    "SHA.1": ("3.3", 4, BC, None),
    "USB.3": ("3.4", 4, BC, None),
    "USB.4": ("3.5", 4, BC, None),
    "USB.5": ("3.6", 5, BC, None),
    "PLL.1": ("3.7", 5, BC, None),
}
_546 = [
    ("ADC.1", 4), ("I2S.1", 4), ("I2S.2", 5), ("I2C.1", 5), ("USART.1", 6),
    ("USART.2", 6), ("SDIO.1", 6), ("USB.1", 7), ("USB.2", 7), ("USB.3", 8),
    ("USB.4", 8), ("USB.5", 8), ("USB.6", 9), ("USB.7", 10), ("USB.8", 10),
    ("USB.9", 11), ("USB.10", 11), ("USB.11", 12), ("USB.12", 12), ("USB.13", 13),
    ("USB.14", 13), ("USB.15", 14), ("SHA.1", 14), ("USB_ROM.1", 15),
    ("USB_ROM.2", 15), ("IAP EEPROM.1", 16), ("USB.16", 16), ("USB.17", 17),
    ("PLL.1", 17),
]  # fmt: skip
LPC546XX = {
    ref: (f"3.{i}", page, ["1A"], None) for i, (ref, page) in enumerate(_546, 1)
}
LPC546XX["Note.1"] = ("5.1", 18, ["1A"], None)
_51 = [
    ("ISP.1", 3), ("ISP.2", 3), ("ADC.1", 4), ("USB.1", 4), ("I2S.1", 5), ("I2S.2", 5),
    ("I2S.3", 6), ("I2C.1", 6), ("USART.1", 6), ("USART.2", 7), ("CRP.1", 7),
    ("USB_ROM.1", 7), ("USB_ROM.2", 8), ("PLL.1", 9),
]  # fmt: skip
LPC51U68 = {ref: (f"3.{i}", page, ["0A"], None) for i, (ref, page) in enumerate(_51, 1)}

EXPECTED = {
    "lpc5410x": LPC5410X,
    "lpc5411x": LPC5411X,
    "lpc540xx": LPC540XX,
    "lpc54018jxm": LPC54018JXM,
    "lpc546xx": LPC546XX,
    "lpc51u68": LPC51U68,
}
E = "https://www.nxp.com/docs/en/errata/"
# family: (document, revision, date, parts)
SOURCE = {
    "lpc5410x": ("ES_LPC5410X", "2.4", "2024-01-19", ["LPC54102", "LPC54101"]),
    "lpc5411x": ("ES_LPC5411X", "1.9", "2024-01-25", ["LPC54114", "LPC54113"]),
    "lpc540xx": (
        "ES_LPC540XX_LPC54S0XX", "2.0", "2024-01-25",
        ["LPC54018", "LPC54016", "LPC54005", "LPC54S018", "LPC54S016", "LPC54S005"],
    ),
    "lpc54018jxm": (
        "LPC54018JxM_LPC54S018JxM", "1.3", "2024-01-27",
        ["LPC54018J2M", "LPC54018J4M", "LPC54S018J2M", "LPC54S018J4M"],
    ),
    "lpc546xx": (
        "ES_LPC546XX", "2.4", "2024-01-25",
        ["LPC54605", "LPC54606", "LPC54607", "LPC54608", "LPC54616", "LPC54618", "LPC54628"],
    ),
    "lpc51u68": ("ES_LPC51U68", "1.4", "2024-06-11", ["LPC51U68"]),
}  # fmt: skip
PARTS = {
    ("lpc5410x", "IRC.1"): [
        "LPC54102J512UK49", "LPC54102J256UK49", "LPC54101J512UK49", "LPC54101J256UK49",
    ],
    ("lpc540xx", "CONFIG.1"): ["LPC54S018JET180"],
    ("lpc540xx", "PART_ID.1"): ["LPC54S018JET180"],
}  # fmt: skip
UNVERIFIED = {
    ("lpc5411x", "I2S.2"): ("vendor_ref",),
    ("lpc51u68", "I2S.2"): ("vendor_ref",),
}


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
        assert list(r.part_numbers) == PARTS.get((family, r.vendor_ref), parts)
        assert tuple(r.unverified_fields) == UNVERIFIED.get((family, r.vendor_ref), ())
        assert r.source.document_id == doc
        assert r.source.document_revision == rev
        assert str(r.source.date) == date
        assert r.source.url == f"{E}{doc}.pdf"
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
        ("LPC54102J512UK49", "1B", 7),
        ("LPC54102J512BD64", "1B", 6),
        ("LPC54101", "1C", 5),
        ("LPC54114J256BD64", "A", 15),
        ("LPC54018JET180", "0A", 16),
        ("LPC54016", "1B", 7),
        ("LPC54S018JET180", "1B", 9),
        ("LPC54018J4MET180", "1C", 7),
        ("LPC54608J512ET180", "1A", 30),
        ("LPC51U68JBD64", "0A", 14),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count
