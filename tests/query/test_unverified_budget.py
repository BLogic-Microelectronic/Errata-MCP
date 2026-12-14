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
    "nxp": (74, 75),
    # ES0596 2.21.2: Table 3 prints that row as 2.20.3, so its revisions are
    # unverified (A-013). ES0644 2.2.9: the extracted workaround drops the
    # name of the RTC clock to use, so the workaround is unverified (B-141).
    # ES0506 2.8.2: printed in the body with no Table 3 row, so its revisions
    # are unverified (B-146). ES0557 2.1.2: the table reader finds no row for
    # it, so its revisions are unverified (B-147); the same for ES0556 2.1.2
    # (B-148). ES0673 2.2.1: described in the body with no Table 3 row, so its
    # revisions and workaround status are unverified (B-157). ES0261 2.3: a
    # section with no 2.x.y number, so the table reader finds no row and its
    # revisions are unverified (B-169). ES0005 2.7.1: described in section 2
    # with no row in Table 4, so its revisions are unverified (A-018). ES0284
    # 2.3 and ES0297 2.3: a section with no 2.x.y number, so the table reader
    # finds no row and its revisions are unverified, as for ES0261 (A-023).
    "st": (33, 35),
    "ti": (16, 16),
}

# vendor: revision maps with any unverified field
REVISION_MAP_BUDGET = {
    "espressif": 0,
    "nordic": 16,
    # LPC55S6x, i.MX RT1170, LPC84x and LPC804: the sheets give revisions by
    # package marking only, with no register value. MCX A17x and A15x/A14x:
    # the sheets name a mask set and say nothing about how to read it. Kinetis
    # K (mask 1N83J): the same (B-114). i.MX RT1060: revisions A and B come
    # from the sheet titles only (B-115).
    "nxp": 8,
    # STM32F030 (ES0219): note 2 on the REV_ID source does not fit the part,
    # so the three maps mark id_source unverified. STM32H7P4/H7P5 (ES0678):
    # Table 2 names no register for REV_ID. STM32F410 (ES0325): Table 3 has a
    # column Z that Table 2 does not list (A-013). STM32F76x/F77x (ES0334):
    # Table 2 names no register for REV_ID (A-015). STM32F334 (ES0258): the
    # sheet prints no REV_ID value, so id_value is null (B-131). STM32F303x6/x8
    # (ES0246): the same (B-132). STM32C551/C552/C562 (ES0661): Table 2 prints
    # no REV_ID (B-138). STM32G563 (ES0656): Table 2 does not list it, so its
    # A and Z come from Table 3 with no REV_ID (B-139). STM32WB09xE (ES0584):
    # Table 2 prints DIE_ID 0x0110 but note 2 calls it a 4-bit field (B-153).
    # STM32WL33Cx and STM32WL33Kx (ES0612): Table 2's flattened cells leave the
    # package pairing of the two Rev B DIE_ID values unsure (B-156).
    # STM32C5A3/C593/C591 (ES0677): Table 2 prints no REV_ID (B-159).
    # STM32N6 (ES0620): the one REV_ID in Table 2 has no clear row, and 2.2.5
    # says DBGMCU_IDCODE does not change between revisions (B-160).
    # STM32L15xxC/D/C-A (ES0240): the flattened Table 2 leaves which part
    # groups carry revisions X and 1 unsure (B-165). STM32F303xD/xE (ES0261):
    # the sheet prints no REV_ID value, so id_value is null (B-169). STM32F373
    # (ES0189) and STM32F378 (ES0230): the same (B-171, B-172). STM32F328C8
    # (ES0260): the same (B-174). STM32MP131/133/135 (ES0539): Table 3 has a
    # revision Z column that Table 2 does not list, so Z has no REV_ID (A-020).
    # STM32F205/207/215/217 (ES0005): the sheet prints no REV_ID value, so
    # id_value is null (A-018). STM32F302xD/xE (ES0284) and STM32F398VE
    # (ES0297): the same (A-023).
    "st": 26,
    # RM48x: the sheets show the package revision code in example markings
    # without saying which code is which revision (B-116).
    "ti": 8,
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
