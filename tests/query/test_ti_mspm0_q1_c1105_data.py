"""Checks on the MSPM0L130x-Q1 (SLAZ754B) and MSPM0C1105/C1106 (SLAZ761D) data."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
L_Q1 = DATA_DIR / "ti" / "mspm0l130xq1" / "errata-slaz754.yaml"
C1105 = DATA_DIR / "ti" / "mspm0c1105" / "errata-slaz761.yaml"

pytestmark = pytest.mark.skipif(
    not (L_Q1.is_file() and C1105.is_file()), reason="MSPM0 data absent"
)

SLAZ754_REFS = (
    [f"ADC_ERR_0{n}" for n in range(1, 7)]
    + ["COMP_ERR_01", "COMP_ERR_02", "COMP_ERR_03", "COMP_ERR_05"]
    + ["CPU_ERR_01", "CPU_ERR_02", "CPU_ERR_03"]
    + ["FLASH_ERR_02", "FLASH_ERR_04", "FLASH_ERR_05", "FLASH_ERR_06"]
    + ["GPIO_ERR_01", "GPIO_ERR_02", "GPIO_ERR_03"]
    + [f"I2C_ERR_{n:02d}" for n in range(1, 11)]
    + ["PMCU_ERR_01", "PMCU_ERR_02", "PMCU_ERR_03", "PMCU_ERR_13"]
    + ["PWREN_ERR_01", "RST_ERR_01"]
    + ["SPI_ERR_01"]
    + [f"SPI_ERR_0{n}" for n in range(3, 8)]
    + ["SYSOSC_ERR_01", "SYSOSC_ERR_02"]
    + ["TIMER_ERR_01", "TIMER_ERR_04", "TIMER_ERR_06"]
    + ["UART_ERR_01", "UART_ERR_02"]
    + [f"UART_ERR_0{n}" for n in range(4, 10)]
    + ["VREF_ERR_01"]
)

SLAZ761_UNMARKED = {"FLASH_ERR_04", "SYSCTL_ERR_02", "SYSCTL_ERR_03", "UART_ERR_02"}


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


def test_slaz754_document_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ754"]
    assert len(SLAZ754_REFS) == 56
    assert {r.vendor_ref for r in recs} == set(SLAZ754_REFS)
    for r in recs:
        assert (r.source.document_revision, str(r.source.date)) == ("B", "2025-08")
        assert r.family == "mspm0l130xq1"
        assert r.source.section == r.vendor_ref
        assert list(r.affected_silicon_revisions) == ["C", "D"], r.id
        assert r.fixed_in_revision is None
        expected = (
            ["affected_silicon_revisions"] if r.vendor_ref == "COMP_ERR_02" else []
        )
        assert list(r.unverified_fields) == expected, r.id


def test_slaz761_document_is_complete(real):
    recs = [r for r in real.records if r.source.document_id == "SLAZ761"]
    refs = {r.vendor_ref for r in recs}
    assert len(recs) == 52
    assert not refs & SLAZ761_UNMARKED
    assert "I2C_ERR_16" in refs
    for r in recs:
        assert (r.source.document_revision, str(r.source.date)) == ("D", "2026-11")
        assert r.family == "mspm0c1105"
        assert list(r.affected_silicon_revisions) == ["B"], r.id
        assert not r.unverified_fields, r.id
        assert "UNICOMM" not in r.title + r.description_summary, r.id


def test_q1_and_plain_l130x_lookups(real):
    q1 = real.find_chip("MSPM0L1306-Q1")
    assert list(q1.part_numbers) == [
        "MSPM0L1304-Q1",
        "MSPM0L1305-Q1",
        "MSPM0L1306-Q1",
        "MSPM0L130x-Q1",
    ]
    assert real.find_chip("MSPM0L130x-Q1").key == q1.key
    assert [r.name for r in q1.revisions] == ["C", "D"]
    assert real.resolve_revision(q1, "1") is None
    plain = real.find_chip("MSPM0L1306")
    assert plain.key != q1.key
    assert "MSPM0L13xx" in plain.part_numbers
    tools = make_query_tools(real)
    spi = tools["check_before_coding"](
        chip="MSPM0L1306-Q1", peripheral="spi", silicon_revision="D"
    )
    ids = {e["id"] for e in spi["errata"]}
    assert "ti-mspm0l130xq1-spi-spi-err-03" in ids
    assert all(i.startswith("ti-mspm0l130xq1-") for i in ids)


def test_c1105_and_c1104_lookups(real):
    c1105 = real.find_chip("MSPM0C1106-Q1")
    assert list(c1105.part_numbers) == ["MSPM0C1105", "MSPM0C1106"]
    assert [r.name for r in c1105.revisions] == ["B"]
    c1104 = real.find_chip("MSPM0C1104")
    assert c1104.key != c1105.key
    assert all(c.key != c1104.key for c in real.find_chips("MSPM0C1105"))
    tools = make_query_tools(real)
    i2c = tools["check_before_coding"](
        chip="MSPM0C1105", peripheral="i2c", silicon_revision="B"
    )
    ids = {e["id"] for e in i2c["errata"]}
    assert "ti-mspm0c1105-i2c-i2c-err-16" in ids
    assert all(i.startswith("ti-mspm0c1105-") for i in ids)
