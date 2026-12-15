"""A fixed budget for `unverified_fields` in the shipped data.

Marking a field unverified tells agents not to rely on it, and it also turns
off checks that compare the field with the source document's tables. So the
number of marks must not grow unnoticed: these counts must match the data
exactly. A PR that adds marks raises the budget here and says why; a PR that
verifies a field lowers it.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest
from errata_guard.core import load_dataset

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# vendor: (records with any unverified field, unverified fields in those records)
RECORD_BUDGET = {
    "espressif": (8, 8),
    "nordic": (4, 4),
    # 31 i.MX RT1170 reference-only records: the sheet names the "i.MX RT1170A",
    # not part numbers, so part_numbers is unverified (B-081). 42 i.MX RT1060
    # records (silicon A 22, B 20): the same, the sheets name no parts (B-115).
    # ES_LPC1125 Note.1: in section 5.1 but not in Table 4, which names its
    # revisions, so its revisions are unverified.
    # ES_LPC82X and ES_LPC83X SYSOSC.2: the table id differs from the section
    # heading (SYSOSC.1), so vendor_ref is unverified; ES_LPC436X_FLASH PMC.1
    # names revision '-', which that sheet's Table 1 lacks. ES_LPC5411X and
    # ES_LPC51U68 I2S.2: the section 3.6 heading says I2S.1.
    # LPC55S2x_LPC552x_ES ADC.1: Table 1 lists 1B, section 3.1 says 0A and 1B.
    "nxp": (81, 82),
    # ES0596 2.21.2: Table 3 prints that row as 2.20.3, so its revisions are
    # unverified (A-013). ES0644 2.2.9: the extracted workaround drops the
    # name of the RTC clock to use, so the workaround is unverified (B-141).
    # ES0506 2.8.2: printed in the body with no Table 3 row, so its revisions
    # are unverified (B-146). ES0673 2.2.1: described in the body with no
    # Table 3 row, so its revisions and workaround status are unverified
    # (B-157). ES0261 2.3: a section with no 2.x.y number, so the table reader
    # finds no row and its revisions are unverified (B-169). ES0005 2.7.1:
    # described in section 2 with no row in Table 4, so its revisions are unverified (A-018). ES0284
    # 2.3 and ES0297 2.3: a section with no 2.x.y number, so the table reader
    # finds no row and its revisions are unverified, as for ES0261 (A-023).
    "st": (31, 33),
    # SPMZ637 (Arm's Cortex-M4F notice, under tm4c123 and tm4c129): the notice
    # gives core revisions (r0p0, r0p1), not TM4C silicon revisions, so the
    # four records' revisions are unverified. SLAZ754 COMP_ERR_02: the table
    # prints it as "COMP_EER_02", so the reader finds no row and its revisions
    # are unverified. SLAZ279, SLAZ281, SLAZ285 and SLAZ287 FLASH28 and SYS8:
    # the sheets do not say whether Rev N or Rev L is newer, so the fixed
    # revision N is unverified. SLAZ354 MPY2: the HTML table marks Rev H and
    # Rev E but not Rev G, and the PDF text did not show which columns hold
    # the two marks, so its revisions and fixed revision are unverified.
    "ti": (30, 31),
}

# vendor: revision maps with any unverified field
REVISION_MAP_BUDGET = {
    "espressif": 0,
    "nordic": 16,
    # LPC55S6x, i.MX RT1170, LPC84x and LPC804: the sheets give revisions by
    # package marking only, with no register value. MCX A17x and A15x/A14x:
    # the sheets name a mask set and say nothing about how to read it. Kinetis
    # K (mask 1N83J): the same (B-114). i.MX RT1060: revisions A and B come
    # from the sheet titles only (B-115). MCX N (mask 1P02G): as for MCX A
    # (B-176). LPC802, LPC81xM, LPC82x and LPC83x: package marking only, as
    # for LPC84x. LPC5410x, LPC540xx, LPC54018JxM, LPC546xx and LPC51U68: the
    # same (field xR of the marking). LPC55S0x, LPC55S1x, LPC55S2x, LPC55S3x
    # and LPC553x: the same, as for LPC55S6x.
    "nxp": 23,
    # STM32F030 (ES0219): note 2 on the REV_ID source does not fit the part,
    # so the three maps mark id_source unverified. STM32H7P4/H7P5 (ES0678):
    # Table 2 names no register for REV_ID. STM32F410 (ES0325): Table 3 has a
    # column Z that Table 2 does not list (A-013). STM32F76x/F77x (ES0334):
    # Table 2 names no register for REV_ID (A-015). STM32F334 (ES0258): the
    # sheet prints no REV_ID value and RM0364 gives only an example, so
    # id_value is null (B-131). STM32C551/C552/C562 (ES0661): Table 2 prints
    # no REV_ID (B-138). STM32G563 (ES0656): Table 2 does not list it, so its
    # A and Z come from Table 3 with no REV_ID (B-139). STM32WB09xE (ES0584):
    # Table 2 prints DIE_ID 0x0110 but note 2 calls it a 4-bit field (B-153).
    # STM32C5A3/C593/C591 (ES0677): Table 2 prints no REV_ID (B-159).
    # STM32MP131/133/135 (ES0539): Table 3 has a revision Z column that Table 2
    # does not list, so Z has no REV_ID (A-020). STM32F302xD/xE (ES0284): the
    # sheet prints no REV_ID value and RM0365 gives only an example (A-023).
    # The F411, F446, N6, WL33Cx, WL33Kx and L15xxC/D/C-A maps left this list
    # once Table 2 was read from the rendered page (A-024); the F205-217,
    # F303x6/x8, F303xD/xE, F328, F373, F378 and F398 maps once their REV_IDs
    # were read from the reference manuals (A-025).
    "st": 13,
    # RM48x: the sheets show the package revision code in example markings
    # without saying which code is which revision (B-116). MSPM0L130x-Q1
    # (SLAZ754) and MSPM0C1105/C1106 (SLAZ761): the sheets do not name the
    # factory-constants register, so id_source is unverified, as on SLAZ741.
    # MSPM0G511x/G5187 (SLVSJM6A): the advisory table's revision letters (B, C)
    # differ from Table 5-1's (A, B), so the map's revisions are unverified.
    # MSP430F5418/F5419/F5436/F5437 (SLAZ279, SLAZ281, SLAZ285, SLAZ287): the
    # sheets list Rev N before Rev L and do not say which is newer.
    "ti": 15,
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def test_record_marks_match_the_budget(dataset):
    records: Counter[str] = Counter()
    fields: Counter[str] = Counter()
    for r in dataset.records:
        if r.unverified_fields:
            records[r.vendor] += 1
            fields[r.vendor] += len(r.unverified_fields)
    actual = {
        v: (records[v], fields[v]) for v in sorted({r.vendor for r in dataset.records})
    }
    expected = {v: RECORD_BUDGET.get(v, (0, 0)) for v in actual}
    assert actual == expected, (
        "unverified_fields changed: update RECORD_BUDGET in this file and say why in the PR"
    )


def test_revision_map_marks_match_the_budget(dataset):
    maps: Counter[str] = Counter(
        m.vendor for m in dataset.revision_maps if m.unverified_fields
    )
    actual = {v: maps[v] for v in sorted({m.vendor for m in dataset.revision_maps})}
    expected = {v: REVISION_MAP_BUDGET.get(v, 0) for v in actual}
    assert actual == expected, (
        "revision map unverified_fields changed: update REVISION_MAP_BUDGET and say why in the PR"
    )
