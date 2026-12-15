"""Records that say a lot trace code or date code limits who is affected fill partially_affected_*.

An agent gets the "only some lots" warning from partially_affected_revisions
and partially_affected_note, not from prose. When a record's own text says
the problem depends on a lot trace code, a date code or a production lot, the
fields must be there. A record whose text mentions such a code for another
reason can opt out with the tag ``lot-code-not-a-limit``.

ST records are left out: for ST the fields mirror the "A/-", "P/-" and "N/-"
cells of the sheet's Table 3 (fixed within the revision), and
importers/source_tables.py checks them against that table. A date code that
ST gives only in the limitation's text goes in the record's date_code field
(tests/core/test_date_code.py).
"""

from __future__ import annotations

import re

import pytest
from mcu_errata_mcp.core import load_dataset

LOT_TEXT = re.compile(r"lot trace code|date code|production lot|first lot", re.IGNORECASE)
OPT_OUT = "lot-code-not-a-limit"


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


def _text(record) -> str:
    parts = [record.title or "", record.description_summary or "", *record.trigger_conditions]
    if record.workaround is not None:
        parts.append(record.workaround.summary or "")
        parts.extend(record.workaround.steps)
    return " ".join(parts)


def test_records_limited_by_lot_or_date_code_say_so_in_the_fields(dataset):
    missing = [
        r.id
        for r in dataset.records
        if not r.reference_only
        and r.vendor != "st"
        and OPT_OUT not in r.tags
        and not r.partially_affected_revisions
        and LOT_TEXT.search(_text(r))
    ]
    assert not missing, (
        "these records name a lot trace code or date code but leave "
        "partially_affected_revisions/partially_affected_note empty; fill them "
        f"from the errata sheet, or tag {OPT_OUT!r} if the code is not a limit: {missing}"
    )


def test_the_opt_out_tag_is_used_only_where_needed(dataset):
    stale = [r.id for r in dataset.records if OPT_OUT in r.tags and not LOT_TEXT.search(_text(r))]
    assert not stale, f"{OPT_OUT!r} on records whose text names no lot or date code: {stale}"


def test_the_check_finds_a_known_case(dataset):
    ids = {r.id for r in dataset.records}
    if "ti-msp430f5304-power-pmm17" not in ids:
        pytest.skip("record not on this branch")
    rec = next(r for r in dataset.records if r.id == "ti-msp430f5304-power-pmm17")
    assert LOT_TEXT.search(_text(rec))
    assert rec.partially_affected_revisions and rec.partially_affected_note
