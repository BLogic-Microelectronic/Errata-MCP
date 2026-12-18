"""MSP430 errata whose text differs between sheets.

The MSP430 importer wrote one text per erratum and reused it on every sheet
that lists it. The 2026-12-18 sample check found that the sheets do not all
agree. Every sheet's section was read in CI with
``importers/ti/section_variants.py`` and the records were set to their own
sheet; these tests keep them there.

- CPU22: all 300 sheets give only a compiler table (TI compiler v4.0.x or
  later with --silicon_errata=CPU22, MSP430-GCC 4.9 build 167 or later, IAR
  not affected); none tells the reader to avoid @PC in assembly.
- PMM11: 32 sheets (the same 32 as for PMM12) give DCO thresholds of 5, 7.5, 10 and 12.5 MHz, the others
  4, 7, 11 and 14 MHz. All give 32, 48, 80 or 100 wait cycles.
- PMM12: 32 sheets give 32, 48, 64 or 80 wait cycles, the others 32, 48, 80
  or 100.
"""

from __future__ import annotations

import pytest

from mcu_errata_mcp.core import load_dataset

_F5_LOW = (
    "SLAZ274 SLAZ275 SLAZ317 SLAZ318 SLAZ319 SLAZ320 SLAZ321 SLAZ322 SLAZ323 "
    "SLAZ326 SLAZ327 SLAZ328 SLAZ329 SLAZ330 SLAZ331 SLAZ332 SLAZ333 SLAZ334 "
    "SLAZ335 SLAZ336 SLAZ337 SLAZ446 SLAZ447 SLAZ490 SLAZ491 SLAZ492 SLAZ493 "
    "SLAZ494 SLAZ495 SLAZ496"
).split()
# The same 32 sheets give the lower PMM11 thresholds and PMM12 cycle counts.
LOW = set(_F5_LOW) | {"SLAZ324", "SLAZ325"}


def _records(ref: str):
    return [r for r in load_dataset().records if r.vendor == "ti" and r.vendor_ref == ref]


def _text(r) -> str:
    w = r.workaround
    return " ".join([r.description_summary, *r.trigger_conditions, w.summary or "", *(w.steps or [])])


def test_cpu22_steps_follow_the_compiler_table():
    records = _records("CPU22")
    assert len(records) == 300
    for r in records:
        steps = " ".join(r.workaround.steps)
        assert "@PC" not in steps, r.id
        assert "--silicon_errata=CPU22" in steps and "4.9 build 167" in steps, r.id


@pytest.mark.parametrize(
    ("ref", "low", "low_text", "high_text"),
    [
        ("PMM11", LOW, "5, 7.5, 10 or 12.5 MHz", "4, 7, 11 or 14 MHz"),
        ("PMM12", LOW, "32, 48, 64 or 80 cycles", "32, 48, 80 or 100 cycles"),
    ],
)
def test_pmm_values_follow_each_sheet(ref, low, low_text, high_text):
    records = _records(ref)
    assert len(records) == 175
    assert low <= {r.source.document_id for r in records}
    for r in records:
        text = _text(r)
        want, other = (low_text, high_text) if r.source.document_id in low else (high_text, low_text)
        assert want in text and other not in text, r.id
