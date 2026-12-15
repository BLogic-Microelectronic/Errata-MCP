"""The shipped LPC55S0x, LPC55S1x, LPC55S2x, LPC55S3x and LPC553x data (reference-only).

From NXP errata sheets LPC55S0x_LPC550x_ES Rev. 1.7, LPC55S1x_LPC551x_ES Rev.
2.0, LPC55S2x_LPC552x_ES Rev. 2.6, LPC55S3x_ES Rev. 1.1 and LPC553x_ES Rev. 1.7:
every entry of their tables, with the revisions each lists, the fix (the first
later revision not listed) and the section and contents-list page.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "nxp" / "lpc55s2x").is_dir(), reason="shipped data not present"
)

A, B, O, OB = ["A"], ["1B"], ["0A"], ["0A", "1B"]
LPC55S0X = {
    "ROM.1": ("3.1", 3, A, None),
    "VBAT_DCDC.1": ("3.2", 3, A, None),
    "CAN-FD.1": ("3.3", 4, A, None),
    "ROM.2": ("3.4", 4, A, None),
    "PUF SRAM.1": ("3.5", 5, A, None),
    "PLL.1": ("3.6", 5, A, None),
    "ROM.3": ("3.7", 6, A, None),
}
LPC55S1X = {
    "ROM.1": ("3.1", 3, A, None),
    "USB.1": ("3.2", 4, A, None),
    "USB.2": ("3.3", 4, A, None),
    "USB.3": ("3.4", 5, A, None),
    "USB.4": ("3.5", 6, A, None),
    "USB.5": ("3.6", 6, A, None),
    "USB.6": ("3.7", 6, A, None),
    "VBAT_DCDC.1": ("3.8", 7, A, None),
    "CAN-FD.1": ("3.9", 7, A, None),
    "ROM.2": ("3.10", 8, A, None),
    "PUF SRAM.1": ("3.11", 8, A, None),
    "PLL.1": ("3.12", 9, A, None),
    "ROM.3": ("3.13", 10, A, None),
}
LPC55S2X = {
    "ADC.1": ("3.1", 4, OB, None),
    "ROM.1": ("3.2", 4, B, None),
    "USB.1": ("3.3", 5, B, None),
    "USB.2": ("3.4", 5, B, None),
    "USB.3": ("3.5", 6, B, None),
    "WAKEIO.1": ("3.6", 7, B, None),
    "USB.4": ("3.7", 7, B, None),
    "USB.5": ("3.8", 7, B, None),
    "USB.6": ("3.9", 8, B, None),
    "DM-AP.1": ("3.10", 8, B, None),
    "VBAT_DCDC.1": ("3.11", 9, B, None),
    "ROM.2": ("3.12", 9, OB, None),
    "ROM.3": ("3.13", 10, B, None),
    "PLL.1": ("3.14", 10, B, None),
    "ISP.1": ("5.1", 11, B, None),
    "ROM.4": ("5.2", 11, B, None),
    "ROM.5": ("5.3", 11, B, None),
    "ROM.10": ("5.4", 12, B, None),
    "ROM.11": ("5.5", 12, B, None),
}
LPC55S3X = {
    "PKC.1": ("3.1", 3, B, None),
    "I3C.1": ("3.2", 3, B, None),
    "I3C.2": ("3.3", 3, B, None),
    "PLL.1": ("3.4", 4, B, None),
    "ROM.1": ("3.5", 4, B, None),
    "CDOG.1": ("3.6", 5, OB, None),
}
LPC553X = {
    "ADC.1": ("3.1", 3, O, "1B"),
    "I3C.1": ("3.2", 3, OB, None),
    "CRP.1": ("3.3", 4, O, "1B"),
    "I3C.2": ("3.4", 4, OB, None),
    "PLL.1": ("3.5", 5, OB, None),
    "CDOG.1": ("3.6", 5, OB, None),
    "ROM.1": ("5.1", 6, B, None),
}
EXPECTED = {
    "lpc55s0x": LPC55S0X,
    "lpc55s1x": LPC55S1X,
    "lpc55s2x": LPC55S2X,
    "lpc55s3x": LPC55S3X,
    "lpc553x": LPC553X,
}
N = "https://www.nxp.com/docs/en/nxp/errata/"
E = "https://www.nxp.com/docs/en/errata/"
# family: (document, revision, date, url prefix, parts)
SOURCE = {
    "lpc55s0x": (
        "LPC55S0x_LPC550x_ES", "1.7", "2023-12-19", N,
        ["LPC55S06", "LPC55S04", "LPC5506", "LPC5504", "LPC5502"],
    ),
    "lpc55s1x": (
        "LPC55S1x_LPC551x_ES", "2.0", "2023-12-19", N,
        ["LPC55S16", "LPC55S14", "LPC5516", "LPC5514", "LPC5512"],
    ),
    "lpc55s2x": (
        "LPC55S2x_LPC552x_ES", "2.6", "2024-07-25", N,
        ["LPC55S28", "LPC55S26", "LPC5528", "LPC5526"],
    ),
    "lpc55s3x": ("LPC55S3x_ES", "1.1", "2024-07-18", E, ["LPC55S36", "LPC55S34"]),
    "lpc553x": ("LPC553x_ES", "1.7", "2025-10-13", E, ["LPC5536", "LPC5534"]),
}  # fmt: skip
PARTS = {
    ("lpc55s0x", "PUF SRAM.1"): ["LPC55S06", "LPC55S04"],
    ("lpc55s1x", "PUF SRAM.1"): ["LPC55S16", "LPC55S14"],
}
UNVERIFIED = {("lpc55s2x", "ADC.1"): ("affected_silicon_revisions",)}
DATE_CODE = {("lpc55s2x", r) for r in ("ISP.1", "ROM.5", "ROM.10", "ROM.11")}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def tools(dataset):
    return make_core_tools(dataset)


@pytest.mark.parametrize("family", sorted(EXPECTED))
def test_every_entry_once_with_its_facts(dataset, family):
    doc, rev, date, prefix, parts = SOURCE[family]
    got = {}
    for r in dataset.records:
        if r.vendor != "nxp" or r.family != family:
            continue
        assert r.vendor_ref not in got
        assert r.reference_only
        assert list(r.part_numbers) == PARTS.get((family, r.vendor_ref), parts)
        assert tuple(r.unverified_fields) == UNVERIFIED.get((family, r.vendor_ref), ())
        assert ("date-code" in r.tags) == ((family, r.vendor_ref) in DATE_CODE)
        assert r.source.document_id == doc
        assert r.source.document_revision == rev
        assert str(r.source.date) == date
        assert r.source.url == f"{prefix}{doc}.pdf"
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
        ("LPC55S06JBD64", "A", 7),
        ("LPC5502JHI48", "A", 6),
        ("LPC55S16JEV98", "A", 13),
        ("LPC5512", "A", 12),
        ("LPC55S28JBD100", "1B", 19),
        ("LPC5526", "0A", 2),
        ("LPC55S36JBD100", "1B", 6),
        ("LPC55S34", "0A", 1),
        ("LPC5536JBD64", "0A", 6),
        ("LPC5534", "1B", 5),
    ],
)
def test_revision_readings(tools, chip, revision, count):
    out = tools["get_errata"](chip=chip, silicon_revision=revision)
    assert out["count"] == count


def test_lpc55s6x_keeps_its_own_group(tools):
    out = tools["get_errata"](chip="LPC55S69", silicon_revision="1B")
    assert {e["id"].split("-")[1] for e in out["errata"]} == {"lpc55"}
