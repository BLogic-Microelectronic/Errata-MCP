"""Checks on the MSP430 sheets added from TI's per-device errata (data/ti/msp430*).

Each sheet's expected advisories and silicon revisions are its advisory tables
(sections 1 to 4) as TI's HTML version of the document marks them, written as
"ID": "revisions with a check mark". See importers/ti/README.md.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import pytest
from errata_guard.core import load_dataset
from errata_guard.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


class Sheet(NamedTuple):
    revision: str
    date: str
    family: str
    parts: tuple[str, ...]
    silicon: list[tuple[str, str]]  # (revision, TLV hardware revision)
    table: dict[str, str]
    unverified: list[str]


TABLE_SLAZ298 = {
    "ADC30": "C",
    "ADC31": "C",
    "ADC39": "C D E F",
    "ADC42": "C D E F",
    "ADC69": "C D E F",
    "CPU46": "C D E F",
    "CPU47": "C D E F",
    "DMA4": "C D E F",
    "DMA7": "C D E F",
    "DMA10": "C D E F",
    "FLASH37": "C",
    "MPY1": "C D E F",
    "PMAP1": "C D E F",
    "PMM9": "C D E F",
    "PMM10": "C",
    "PMM11": "C D E F",
    "PMM12": "C D E F",
    "PMM14": "C D E F",
    "PMM15": "C D E F",
    "PMM17": "C",
    "PMM18": "C D E F",
    "PMM20": "C D E F",
    "PORT15": "C D E F",
    "PORT16": "C D E F",
    "PORT19": "C D E F",
    "PORT30": "C D E F",
    "RTC3": "C D E F",
    "RTC6": "C D E F",
    "SYS12": "C D E F",
    "SYS14": "C",
    "SYS16": "C D E F",
    "SYS18": "C D E F",
    "TAB23": "C",
    "TB25": "C D E F",
    "UCS6": "C",
    "UCS7": "C D E F",
    "UCS9": "C D E F",
    "UCS10": "C",
    "UCS11": "C D E F",
    "USB8": "C",
    "USB9": "C D E F",
    "USB10": "C D E F",
    "USB12": "C D E F",
    "USCI26": "C D E F",
    "USCI30": "C",
    "USCI31": "C D E F",
    "USCI34": "C D E F",
    "USCI35": "C D E F",
    "USCI39": "C D E F",
    "USCI40": "C D E F",
    "WDG4": "C D E F",
    "BSL6": "D E",
    "BSL7": "C D E",
    "JTAG20": "C D E F",
    "EEM11": "C D E F",
    "EEM13": "C D E F",
    "EEM17": "C D E F",
    "EEM19": "C D E F",
    "EEM21": "C D E F",
    "EEM23": "C D E F",
    "JTAG26": "C D E F",
    "JTAG27": "C D E F",
    "CPU21": "C D E F",
    "CPU22": "C D E F",
    "CPU39": "C D E F",
    "CPU40": "C D E F",
}  # fmt: skip
TABLE_SLAZ299 = {
    "ADC30": "C",
    "ADC31": "C",
    "ADC39": "C D E F",
    "ADC42": "C D E F",
    "ADC69": "C D E F",
    "COMP10": "C D E F",
    "CPU46": "C D E F",
    "CPU47": "C D E F",
    "DMA4": "C D E F",
    "DMA7": "C D E F",
    "DMA10": "C D E F",
    "FLASH37": "C",
    "MPY1": "C D E F",
    "PMAP1": "C D E F",
    "PMM9": "C D E F",
    "PMM10": "C",
    "PMM11": "C D E F",
    "PMM12": "C D E F",
    "PMM14": "C D E F",
    "PMM15": "C D E F",
    "PMM17": "C",
    "PMM18": "C D E F",
    "PMM20": "C D E F",
    "PORT15": "C D E F",
    "PORT16": "C D E F",
    "PORT19": "C D E F",
    "PORT30": "C D E F",
    "RTC3": "C D E F",
    "RTC6": "C D E F",
    "SYS12": "C D E F",
    "SYS14": "C",
    "SYS16": "C D E F",
    "SYS18": "C D E F",
    "TAB23": "C",
    "TB25": "C D E F",
    "UCS6": "C",
    "UCS7": "C D E F",
    "UCS9": "C D E F",
    "UCS10": "C",
    "UCS11": "C D E F",
    "USB8": "C",
    "USB9": "C D E F",
    "USB10": "C D E F",
    "USB12": "C D E F",
    "USCI26": "C D E F",
    "USCI30": "C",
    "USCI31": "C D E F",
    "USCI34": "C D E F",
    "USCI35": "C D E F",
    "USCI39": "C D E F",
    "USCI40": "C D E F",
    "WDG4": "C D E F",
    "BSL6": "D E",
    "BSL7": "C D E",
    "JTAG20": "C D E F",
    "EEM11": "C D E F",
    "EEM13": "C D E F",
    "EEM17": "C D E F",
    "EEM19": "C D E F",
    "EEM21": "C D E F",
    "EEM23": "C D E F",
    "JTAG26": "C D E F",
    "JTAG27": "C D E F",
    "CPU21": "C D E F",
    "CPU22": "C D E F",
    "CPU39": "C D E F",
    "CPU40": "C D E F",
}  # fmt: skip
TABLE_SLAZ302 = {
    "COMP10": "C D E F G H I K",
    "CPU37": "C D E F G H I K",
    "CPU47": "C D E F G H I K",
    "DMA4": "C D E F G H I K",
    "DMA7": "C D E F G H I K",
    "DMA8": "C D E F G H I K",
    "DMA10": "C D E F G H I K",
    "FLASH33": "C D E F G H I K",
    "FLASH34": "C D E F G H I K",
    "FLASH35": "C D",
    "FLASH37": "C D E",
    "MPY1": "C D E F G H I K",
    "PMAP1": "C D E F G H I K",
    "PMM9": "C D E F G H I K",
    "PMM10": "C D E",
    "PMM11": "C D E F G H I K",
    "PMM12": "C D E F G H I K",
    "PMM14": "C D E F G H I K",
    "PMM15": "C D E F G H I K",
    "PMM17": "C D E",
    "PMM18": "C D E F G H I K",
    "PMM20": "C D E F G H I K",
    "PORT15": "C D E F G H I K",
    "PORT16": "C D E F G H I K",
    "PORT19": "C D E F G H I K",
    "PORT24": "C D E F G H I K",
    "RTC3": "C D E F G H I K",
    "RTC6": "C D E F G H I K",
    "SYS10": "C D E",
    "SYS12": "C D E",
    "SYS14": "C D E",
    "SYS16": "C D E F G H I K",
    "SYS18": "C D E F G H I K",
    "TAB23": "C D E F G H I K",
    "USB4": "C D E",
    "USB6": "C D E",
    "USB8": "C D E",
    "USB9": "C D E F G",
    "USB10": "C D E F G H I K",
    "USB11": "I",
    "USB12": "C D E F G H I K",
    "USB13": "I",
    "USCI26": "C D E F G H I K",
    "USCI30": "C D E F G H I K",
    "USCI31": "C D E F G H I K",
    "USCI34": "C D E F G H I K",
    "USCI35": "C D E F G H I K",
    "USCI39": "C D E F G H I K",
    "USCI40": "C D E F G H I K",
    "WDG4": "C D E F G H I K",
    "BSL6": "F G H",
    "BSL7": "C D E F G H I",
    "JTAG20": "C D E F G H I K",
    "EEM9": "C D E F G H I K",
    "EEM11": "C D E F G H I K",
    "EEM13": "C D E F G H I K",
    "EEM14": "C D E F G H I K",
    "EEM15": "C D E F G H I K",
    "EEM16": "C D E F G H I K",
    "EEM17": "C D E F G H I K",
    "EEM19": "C D E F G H I K",
    "EEM21": "C D E F G H I K",
    "EEM23": "C D E F G H I K",
    "JTAG26": "C D E F G H I K",
    "JTAG27": "C D E F G H I K",
    "CPU21": "C D E F G H I K",
    "CPU22": "C D E F G H I K",
    "CPU23": "C D E F G H I K",
    "CPU26": "C D E F G H I K",
    "CPU27": "C D E F G H I K",
    "CPU28": "C D E F G H I K",
    "CPU29": "C D E F G H I K",
    "CPU30": "C D E F G H I K",
    "CPU31": "C D E F G H I K",
    "CPU32": "C D E F G H I K",
    "CPU33": "C D E F G H I K",
    "CPU34": "C D E F G H I K",
    "CPU35": "C D E F G H I K",
    "CPU39": "C D E F G H I K",
    "CPU40": "C D E F G H I K",
}  # fmt: skip
TABLE_SLAZ307 = {
    "ADC25": "C D E F G H I",
    "ADC27": "C D E",
    "ADC29": "E",
    "ADC42": "C D E F G H I K",
    "ADC69": "C D E F G H I K",
    "COMP10": "C D E F G H I K",
    "CPU37": "C D E F G H I K",
    "CPU47": "C D E F G H I K",
    "DMA4": "C D E F G H I K",
    "DMA7": "C D E F G H I K",
    "DMA8": "C D E F G H I K",
    "DMA10": "C D E F G H I K",
    "FLASH33": "C D E F G H I K",
    "FLASH34": "C D E F G H I K",
    "FLASH35": "C D",
    "FLASH37": "C D E",
    "MPY1": "C D E F G H I K",
    "PMAP1": "C D E F G H I K",
    "PMM9": "C D E F G H I K",
    "PMM10": "C D E",
    "PMM11": "C D E F G H I K",
    "PMM12": "C D E F G H I K",
    "PMM14": "C D E F G H I K",
    "PMM15": "C D E F G H I K",
    "PMM17": "C D E",
    "PMM18": "C D E F G H I K",
    "PMM20": "C D E F G H I K",
    "PORT15": "C D E F G H I K",
    "PORT16": "C D E F G H I K",
    "PORT19": "C D E F G H I K",
    "PORT24": "C D E F G H I K",
    "RTC3": "C D E F G H I K",
    "RTC6": "C D E F G H I K",
    "SYS10": "C D E",
    "SYS12": "C D E",
    "SYS14": "C D E",
    "SYS16": "C D E F G H I K",
    "SYS18": "C D E F G H I K",
    "TAB23": "C D E F G H I K",
    "USB4": "C D E",
    "USB6": "C D E",
    "USB8": "C D E",
    "USB9": "C D E F G",
    "USB10": "C D E F G H I K",
    "USB11": "I",
    "USB12": "C D E F G H I K",
    "USB13": "I",
    "USCI26": "C D E F G H I K",
    "USCI30": "C D E F G H I K",
    "USCI31": "C D E F G H I K",
    "USCI34": "C D E F G H I K",
    "USCI35": "C D E F G H I K",
    "USCI39": "C D E F G H I K",
    "USCI40": "C D E F G H I K",
    "WDG4": "C D E F G H I K",
    "BSL6": "F G H",
    "BSL7": "C D E F G H I",
    "JTAG20": "C D E F G H I K",
    "EEM9": "C D E F G H I K",
    "EEM11": "C D E F G H I K",
    "EEM13": "C D E F G H I K",
    "EEM14": "C D E F G H I K",
    "EEM15": "C D E F G H I K",
    "EEM16": "C D E F G H I K",
    "EEM17": "C D E F G H I K",
    "EEM19": "C D E F G H I K",
    "EEM21": "C D E F G H I K",
    "EEM23": "C D E F G H I K",
    "JTAG26": "C D E F G H I K",
    "JTAG27": "C D E F G H I K",
    "CPU21": "C D E F G H I K",
    "CPU22": "C D E F G H I K",
    "CPU23": "C D E F G H I K",
    "CPU26": "C D E F G H I K",
    "CPU27": "C D E F G H I K",
    "CPU28": "C D E F G H I K",
    "CPU29": "C D E F G H I K",
    "CPU30": "C D E F G H I K",
    "CPU31": "C D E F G H I K",
    "CPU32": "C D E F G H I K",
    "CPU33": "C D E F G H I K",
    "CPU34": "C D E F G H I K",
    "CPU35": "C D E F G H I K",
    "CPU39": "C D E F G H I K",
    "CPU40": "C D E F G H I K",
}  # fmt: skip

SHEETS = {
    "SLAZ298": Sheet(
        "AC",
        "2021-08-27",
        "msp430f5507",
        ("MSP430F5507",),
        [("C", "0x12"), ("D", "0x13"), ("E", "0x14"), ("F", "0x15")],
        TABLE_SLAZ298,
        [],
    ),
    "SLAZ299": Sheet(
        "AD",
        "2021-08-27",
        "msp430f5508",
        ("MSP430F5508",),
        [("C", "0x12"), ("D", "0x13"), ("E", "0x14"), ("F", "0x15")],
        TABLE_SLAZ299,
        [],
    ),
    "SLAZ300": Sheet(
        "AD",
        "2021-08-27",
        "msp430f5509",
        ("MSP430F5509",),
        [("C", "0x12"), ("D", "0x13"), ("E", "0x14"), ("F", "0x15")],
        TABLE_SLAZ299,
        [],
    ),
    "SLAZ301": Sheet(
        "AD",
        "2021-08-27",
        "msp430f5510",
        ("MSP430F5510",),
        [("C", "0x12"), ("D", "0x13"), ("E", "0x14"), ("F", "0x15")],
        TABLE_SLAZ299,
        [],
    ),
    "SLAZ302": Sheet(
        "AC",
        "2021-05-19",
        "msp430f5513",
        ("MSP430F5513",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ302,
        [],
    ),
    "SLAZ303": Sheet(
        "AC",
        "2021-05-19",
        "msp430f5514",
        ("MSP430F5514",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ302,
        [],
    ),
    "SLAZ304": Sheet(
        "AC",
        "2021-05-19",
        "msp430f5515",
        ("MSP430F5515",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ302,
        [],
    ),
    "SLAZ305": Sheet(
        "AC",
        "2021-05-19",
        "msp430f5517",
        ("MSP430F5517",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ302,
        [],
    ),
    "SLAZ306": Sheet(
        "AC",
        "2021-05-19",
        "msp430f5519",
        ("MSP430F5519",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ302,
        [],
    ),
    "SLAZ307": Sheet(
        "AD",
        "2021-05-19",
        "msp430f5521",
        ("MSP430F5521",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
    "SLAZ308": Sheet(
        "AD",
        "2021-05-19",
        "msp430f5522",
        ("MSP430F5522",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
    "SLAZ309": Sheet(
        "AE",
        "2021-05-19",
        "msp430f5524",
        ("MSP430F5524",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
    "SLAZ310": Sheet(
        "AD",
        "2021-05-19",
        "msp430f5525",
        ("MSP430F5525",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
    "SLAZ311": Sheet(
        "AE",
        "2021-05-19",
        "msp430f5526",
        ("MSP430F5526",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
    "SLAZ312": Sheet(
        "AD",
        "2021-05-19",
        "msp430f5527",
        ("MSP430F5527",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
    "SLAZ313": Sheet(
        "AE",
        "2021-05-19",
        "msp430f5528",
        ("MSP430F5528",),
        [
            ("C", "0x12"),
            ("D", "0x13"),
            ("E", "0x14"),
            ("F", "0x15"),
            ("G", "0x16"),
            ("H", "0x17"),
            ("I", "0x18"),
            ("K", "0x19"),
        ],
        TABLE_SLAZ307,
        [],
    ),
}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def _present(doc: str) -> bool:
    sheet = SHEETS[doc]
    return (DATA_DIR / "ti" / sheet.family / f"errata-{doc.lower()}.yaml").is_file()


@pytest.mark.parametrize("doc", sorted(SHEETS))
def test_sheet_matches_its_tables(real, doc):
    if not _present(doc):
        pytest.skip(f"{doc} data absent")
    sheet = SHEETS[doc]
    order = [name for name, _ in sheet.silicon]
    recs = {r.vendor_ref: r for r in real.records if r.source.document_id == doc}
    assert sorted(recs) == sorted(sheet.table)
    assert len([r for r in real.records if r.source.document_id == doc]) == len(
        sheet.table
    )
    for ref, rec in recs.items():
        assert rec.id.startswith(f"ti-{sheet.family}-"), rec.id
        assert rec.id.endswith(f"-{ref.lower()}"), rec.id
        assert rec.family == sheet.family
        assert tuple(rec.part_numbers) == sheet.parts, rec.id
        assert rec.source.document_revision == sheet.revision
        assert str(rec.source.date) == sheet.date
        assert rec.source.section == ref
        assert rec.source.url == f"https://www.ti.com/lit/pdf/{doc}"
        revs = list(rec.affected_silicon_revisions)
        assert revs == sheet.table[ref].split(), rec.id
        last = order.index(revs[-1])
        nxt = order[last + 1] if last + 1 < len(order) else None
        assert rec.fixed_in_revision == nxt, rec.id
        assert bool(rec.unverified_fields) == (ref in sheet.unverified), rec.id


@pytest.mark.parametrize("doc", sorted(SHEETS))
def test_sheet_revision_map(real, doc):
    if not _present(doc):
        pytest.skip(f"{doc} data absent")
    sheet = SHEETS[doc]
    for part in sheet.parts:
        chip = real.find_chip(part)
        assert [r.name for r in chip.revisions] == [n for n, _ in sheet.silicon]
        for name, value in sheet.silicon:
            assert real.resolve_revision(chip, value).name == name


def test_check_before_coding_on_a_usb_part(real):
    if not _present("SLAZ313"):
        pytest.skip("SLAZ313 data absent")
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430F5528", peripheral="usbd", silicon_revision="K"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"USB10", "USB12", "SYS18"} <= refs
    assert "USB9" not in refs  # fixed in revision H


def test_check_before_coding_on_an_f550x_clock(real):
    if not _present("SLAZ301"):
        pytest.skip("SLAZ301 data absent")
    tools = make_query_tools(real)
    got = tools["check_before_coding"](
        chip="MSP430F5510", peripheral="clock", silicon_revision="F"
    )
    refs = {e["vendor_ref"] for e in got["errata"]}
    assert {"UCS7", "UCS9", "UCS11"} <= refs
    assert not {"UCS6", "UCS10"} & refs  # revision C only
