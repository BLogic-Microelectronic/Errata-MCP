"""Every record whose workaround is available or partial lists its steps.

The steps come from the record's own errata sheet. Where that sheet marks a
workaround in its summary table but gives no action to take, the record carries
the tag ``no-steps-in-source`` instead, so a reviewer sees the gap on purpose.
"""

from functools import cache
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parents[2] / "data"
MARKER = "no-steps-in-source"


@cache
def _all_records():
    # Parsed once for the three tests below, with libyaml where PyYAML has it.
    # Reference-only records (schema v0.3) keep no workaround and are skipped.
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return tuple(
        (path.relative_to(DATA).as_posix(), record)
        for path in sorted(DATA.rglob("errata-*.yaml"))
        for record in yaml.load(path.read_text(encoding="utf-8"), Loader=loader)["records"]
        if not record.get("reference_only")
    )


def _records():
    yield from _all_records()


def test_workarounds_have_steps_or_marker():
    missing = []
    for path, record in _records():
        workaround = record.get("workaround") or {}
        if workaround.get("status") not in ("available", "partial"):
            continue
        if not workaround.get("steps") and MARKER not in record.get("tags", []):
            missing.append(f"{path}: {record['id']}")
    assert not missing, (
        "Records with an available or partial workaround need steps from their "
        f"sheet, or the tag '{MARKER}' when the sheet gives none:\n" + "\n".join(missing)
    )


def test_marker_only_where_steps_are_absent():
    wrong = [
        f"{path}: {record['id']}"
        for path, record in _records()
        if MARKER in record.get("tags", [])
        and (
            (record.get("workaround") or {}).get("steps")
            or (record.get("workaround") or {}).get("status") not in ("available", "partial")
        )
    ]
    assert not wrong, f"'{MARKER}' is only for records with an available or partial workaround and no steps:\n" + "\n".join(wrong)


def test_steps_count_is_recorded():
    # Guards against a bulk edit silently dropping steps. 12,741 on 2026-12-15,
    # after the 26 TI CPU31 records (no workaround in their sheets) lost their
    # step and the STM32MP1/MP2 records moved to branch parked/stm32mp.
    with_steps = sum(1 for _, r in _records() if (r.get("workaround") or {}).get("steps"))
    assert with_steps >= 12_700
