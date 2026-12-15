"""Order errata so the ones an agent must act on come first.

Earlier keys win:

1. without a known revision: errata that affect the chip's newest revision
   before errata that only affect older silicon (old silicon is rarely used);
2. direct peripheral match before a related (tag) match;
3. impact, when the record states it (schema v0.2, only set when the vendor
   document states the effect): permanent hardware damage first; then
   security, data corruption and hangs/resets; then functional or unstated;
   then performance; then cosmetic;
4. detectability: ``static`` (the code can avoid it) before ``revision_check``
   before ``documentation_only``;
5. workaround: ``none`` before ``partial`` before ``available`` (an erratum with
   no workaround is the riskiest to miss);
6. id, so the order is stable.
"""

from __future__ import annotations

from mcu_errata_mcp.core import ChipInfo, ErrataRecord

_DETECTABILITY = {"static": 0, "revision_check": 1, "documentation_only": 2}
_WORKAROUND = {"none": 0, "not_summarized": 0, "partial": 1, "available": 2}
_IMPACT = {
    "hardware_damage": -1,
    "security": 0,
    "data_corruption": 0,
    "hang_or_reset": 0,
    "functional": 1,
    "performance": 2,
    "cosmetic": 3,
}
_IMPACT_UNSTATED = 1


def sort_key(
    record: ErrataRecord,
    *,
    match: str = "peripheral",
    chip: ChipInfo | None = None,
    revision_known: bool = True,
) -> tuple:
    newest_affected = 0
    if not revision_known and chip is not None and chip.revisions:
        newest_affected = 0 if record.affects(chip.revisions[-1].name) else 1
    return (
        newest_affected,
        0 if match == "peripheral" else 1,
        _IMPACT.get(record.impact.value, _IMPACT_UNSTATED)
        if record.impact is not None
        else _IMPACT_UNSTATED,
        _DETECTABILITY.get(record.detectability.value, 9),
        _WORKAROUND.get(record.workaround.status.value, 9),
        record.id,
    )
