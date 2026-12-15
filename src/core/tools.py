"""The core MCP tools: list_chips, get_errata, get_workaround.

Answers are written for coding agents: short, structured, and every errata
entry carries its source document and link. Lookup failures come back as tool
errors whose message lists the valid choices, so the agent can retry.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar, cast

from mcp.server.mcpserver.exceptions import ToolError

from .errors import McuErrataMcpError
from .loader import ErrataDataset
from .models import ChipInfo, ErrataRecord, IdEncoding
from .resolve import read_revision, record_applies_to_part, resolve_chip
from .schemas import GetErrataAnswer, GetWorkaroundAnswer, ListChipsAnswer
from .vocabulary import canonical_peripheral

F = TypeVar("F", bound=Callable[..., Any])

PARTIAL_NOTE = (
    "partially_affected_revisions are affected only in some batches; treat them "
    "as affected unless you know your batch is not."
)
HANDLED_BY_NOTE = (
    "handled_by names software that already applies the workaround; code that "
    "uses it needs nothing more, code that accesses the hardware directly still does."
)
UNVERIFIED_NOTE = (
    "Values named in unverified_fields could not be confirmed from the source "
    "document; check the cited section before relying on them."
)
DATE_CODE_NOTE = (
    "Errata with date_code affect only parts with those package date codes (the "
    "manufacturing week printed on the chip). Ask the user for the date code on "
    "the package; if it is unknown, treat the part as affected."
)
REFERENCE_ONLY_NOTE = (
    "reference_only errata store only the erratum id, revisions and a link, with no "
    "summary or workaround; read the cited section of the source document before "
    "writing code for the affected peripheral."
)


def _tool_errors(fn: F) -> F:
    """Turn expected lookup errors into MCP tool errors the agent can read."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except McuErrataMcpError as exc:
            raise ToolError(str(exc)) from exc

    return wrapper  # type: ignore[return-value]


def make_core_tools(dataset: ErrataDataset) -> dict[str, Callable[..., Any]]:
    """Build the core tool functions bound to ``dataset``, keyed by tool name."""

    @_tool_errors
    def list_chips(
        vendor: str | None = None,
        family: str | None = None,
        offset: int = 0,
        limit: int | None = None,
    ) -> ListChipsAnswer:
        """List the chips mcu-errata-mcp has errata for.

        Use the part numbers shown here as the `chip` argument of get_errata.
        vendor: e.g. "st", "espressif", "nordic", "ti", "nxp".
        family: e.g. "stm32h7", "esp32s3", "nrf52".
        With no filter, each chip gets a short entry (part numbers and errata
        count). With a vendor or family, entries also give the silicon
        revisions, where software reads the revision value (`revision_id`;
        each revision's `id_value` is the value read there) and the source.
        Answers come in pages (100 short or 25 full entries by default, at
        most 200): `count` is the total, and `next_offset`, when present, is
        the `offset` to ask for next.
        """
        chips = dataset.chips(vendor)
        if family is not None and family.strip():
            wanted = family.strip().lower()
            chips = [c for c in chips if c.family == wanted]
        short = vendor is None and not (family and family.strip())
        if limit is None or limit <= 0:
            limit = LIST_CHIPS_SHORT_PAGE if short else LIST_CHIPS_FULL_PAGE
        limit = min(limit, LIST_CHIPS_MAX_PAGE)
        offset = max(offset, 0)
        page = chips[offset : offset + limit]
        out: dict[str, Any] = {
            "chips": [_chip_short_view(c) if short else _chip_view(c) for c in page],
            "count": len(chips),
            "offset": offset,
        }
        notes: list[str] = []
        if short:
            vendors = sorted({c.vendor for c in chips})
            notes.append(f"{LIST_CHIPS_SHORT_NOTE} Vendors: {', '.join(vendors)}.")
        if offset + limit < len(chips):
            out["next_offset"] = offset + limit
            notes.append(
                f"Entries {offset + 1} to {offset + len(page)} of {len(chips)}; "
                f"ask again with offset {offset + limit} for more, or narrow with a "
                "vendor or family."
            )
        if notes:
            out["notes"] = notes
        return cast(ListChipsAnswer, out)

    @_tool_errors
    def get_errata(
        chip: str,
        silicon_revision: str | int | None = None,
        peripheral: str | None = None,
    ) -> GetErrataAnswer:
        """Known silicon errata for a chip, before you write code for it.

        chip: part number or series, e.g. "STM32F407VGT6", "STM32F407",
          "ESP32-S3" or the ESP-IDF target name "esp32s3".
        silicon_revision: revision name (e.g. "A", "v3.1") or the value read
          from the chip's revision register (e.g. "0x1000"; ESP-IDF's 301 for
          v3.1; a Nordic build code from the marking, "QIAA-F00", or FICR
          INFO.VARIANT, "AAF0"). Leave empty if unknown: errata for every revision are returned
          and each entry lists the revisions it affects.
        peripheral: e.g. "adc", "i2c", "can". Vendor names such as "twai" or
          "uart" are accepted. Leave empty for all.

        Each entry has a one-line workaround; call get_workaround(id) for the
        steps and trigger conditions. Without a peripheral, a chip with many
        errata gets short entries (no workaround text or source link) and a
        count per peripheral; ask again with a peripheral for full entries.
        """
        info = resolve_chip(dataset, chip)
        given = silicon_revision is not None and str(silicon_revision).strip() != ""
        reading = read_revision(dataset, info, silicon_revision) if given else None
        rev = reading.revision if reading else None
        records: list[ErrataRecord] = []
        other_parts: list[ErrataRecord] = []
        for record in dataset.records_for_chip(
            info,
            silicon_revision=rev.name if rev else None,
            peripheral=peripheral,
        ):
            if record_applies_to_part(record, chip, info):
                records.append(record)
            else:
                other_parts.append(record)
        short = not peripheral and len(records) > SHORT_ENTRIES_ABOVE
        out: dict[str, Any] = {
            "chip": {
                "vendor": info.vendor,
                "family": info.family,
                "part_numbers": list(info.part_numbers),
            },
            "silicon_revision": reading.label if reading else None,
            "peripheral": _peripheral_name(peripheral) if peripheral else None,
            "count": len(records),
            "errata": [_short_entry(r) if short else _entry(r) for r in records],
        }
        notes = []
        if reading and reading.note:
            notes.append(reading.note)
        if rev is None:
            notes.append(
                "No silicon revision given: all revisions are included. Read "
                f"{_revision_location(info)} to narrow the list."
            )
        if other_parts:
            parts = sorted({p for r in other_parts for p in r.part_numbers})
            n = len(other_parts)
            what = "1 erratum in this chip group applies" if n == 1 else (
                f"{n} errata in this chip group apply"
            )
            notes.append(
                f"{what} only to {', '.join(parts)}, not to {chip.strip()}; "
                f"{'it is' if n == 1 else 'they are'} left out."
            )
        if peripheral and not records and not other_parts:
            known = dataset.peripherals(info)
            notes.append(f"No errata for this peripheral. Peripherals with errata: {', '.join(known)}.")
        if any(r.partially_affected_revisions for r in records):
            notes.append(PARTIAL_NOTE)
        if any(r.workaround.handled_by for r in records):
            notes.append(HANDLED_BY_NOTE)
        if any(r.unverified_fields for r in records):
            notes.append(UNVERIFIED_NOTE)
        if any(r.reference_only for r in records):
            notes.append(REFERENCE_ONLY_NOTE)
        if any(r.date_code for r in records):
            notes.append(DATE_CODE_NOTE)
        if short:
            out["by_peripheral"] = _count_by_peripheral(records)
            out["documents"] = _documents(records)
            notes.append(
                f"{len(records)} errata, so entries are short: pass peripheral= for full "
                "entries with workarounds, or call get_workaround(id) for one erratum."
            )
        if notes:
            out["notes"] = notes
        return cast(GetErrataAnswer, out)

    @_tool_errors
    def get_workaround(errata_id: str) -> GetWorkaroundAnswer:
        """Full details of one erratum: what triggers it and how to work around it.

        errata_id: an id returned by get_errata.
        """
        record = dataset.get_record(errata_id)
        if record is None:
            raise ToolError(
                f"unknown errata id {errata_id!r}; call get_errata(chip=...) to list ids"
            )
        out: dict[str, Any] = {
            "id": record.id,
            "title": record.title,
            "chip": {"vendor": record.vendor, "family": record.family, "part_numbers": list(record.part_numbers)},
            "peripheral": record.peripheral,
            "affected_silicon_revisions": list(record.affected_silicon_revisions),
            "fixed_in_revision": record.fixed_in_revision,
            "description": record.description_summary,
            "trigger_conditions": list(record.trigger_conditions),
            "workaround": record.workaround.to_dict(),
            "detectability": record.detectability.value,
            "source": {
                "citation": record.source.citation(),
                "url": record.source.url,
                "document_id": record.source.document_id,
                "document_revision": record.source.document_revision,
                "date": record.source.date,
                "section": record.source.section,
            },
        }
        if record.source.archive_url:
            out["source"]["archive_url"] = record.source.archive_url
        notes = []
        if record.partially_affected_revisions:
            out["partially_affected_revisions"] = list(record.partially_affected_revisions)
            out["partially_affected_note"] = record.partially_affected_note
            notes.append(PARTIAL_NOTE)
        if record.impact is not None:
            out["impact"] = record.impact.value
        if record.date_code is not None:
            out["date_code"] = record.date_code.to_dict()
            notes.append(DATE_CODE_NOTE)
        if record.workaround.handled_by:
            notes.append(HANDLED_BY_NOTE)
        if record.vendor_ref:
            out["vendor_ref"] = record.vendor_ref
        if record.unverified_fields:
            out["unverified_fields"] = list(record.unverified_fields)
            notes.append(UNVERIFIED_NOTE)
        if record.reference_only:
            out["reference_only"] = True
            notes.append(REFERENCE_ONLY_NOTE)
        if notes:
            out["notes"] = notes
        return cast(GetWorkaroundAnswer, out)

    return {
        "list_chips": list_chips,
        "get_errata": get_errata,
        "get_workaround": get_workaround,
    }


def _peripheral_name(name: str) -> str:
    n = name.strip().lower()
    return canonical_peripheral(n) or n


def _revision_location(chip: ChipInfo) -> str:
    ids = chip.revision_map.id_source
    if " " in ids.location or " " in ids.field:
        # Prose such as "Package marking or FICR INFO.VARIANT": a dotted
        # register path would read wrongly.
        return f"{ids.location}: {ids.field}"
    return f"{ids.location}.{ids.field}"


LIST_CHIPS_SHORT_PAGE = 100
LIST_CHIPS_FULL_PAGE = 25
LIST_CHIPS_MAX_PAGE = 200

LIST_CHIPS_SHORT_NOTE = (
    "Short entries. Ask list_chips with a vendor or family for silicon "
    "revisions, where to read the revision value, and source links."
)


def _chip_short_view(chip: ChipInfo) -> dict[str, Any]:
    return {
        "vendor": chip.vendor,
        "family": chip.family,
        "part_numbers": list(chip.part_numbers),
        "errata_count": chip.errata_count,
    }


def _chip_view(chip: ChipInfo) -> dict[str, Any]:
    m = chip.revision_map
    view: dict[str, Any] = {
        "vendor": chip.vendor,
        "family": chip.family,
        "part_numbers": list(chip.part_numbers),
        "revision_id": _revision_location(chip),
        "revisions": [r.to_dict() for r in chip.revisions],
        "errata_count": chip.errata_count,
        "source": m.source.citation(),
        "source_url": m.source.url,
    }
    if m.id_encoding is not IdEncoding.RAW:
        view["id_encoding"] = m.id_encoding.value
    if m.excluded_part_prefixes:
        view["excluded_part_prefixes"] = list(m.excluded_part_prefixes)
    if m.device_id:
        view["device_id"] = m.device_id
    if m.id_value_source:
        view["id_value_source"] = m.id_value_source.citation()
        view["id_value_source_url"] = m.id_value_source.url
    if m.unverified_fields:
        view["unverified_fields"] = list(m.unverified_fields)
    return view


# Without a peripheral filter, chips with more errata than this get short entries:
# a full answer for a 158-erratum chip is about 30,000 tokens of an agent's context.
SHORT_ENTRIES_ABOVE = 30


# Fields a short entry keeps from ErrataRecord.summary(): enough to tell whether an
# erratum touches the code at hand; the rest is one get_workaround(id) away.
_SHORT_KEYS = (
    "id",
    "title",
    "peripheral",
    "affected_silicon_revisions",
    "partially_affected_revisions",
    "workaround_status",
    "handled_by",
    "impact",
    "date_code",
    "unverified_fields",
    "reference_only",
)


def _short_entry(record: ErrataRecord) -> dict[str, Any]:
    full = record.summary()
    entry = {k: full[k] for k in _SHORT_KEYS if k in full}
    entry["section"] = record.source.section
    return entry


def _documents(records: list[ErrataRecord]) -> list[dict[str, str | None]]:
    """Each source document once; short entries give only their section."""
    seen: dict[tuple[str, str], dict[str, str | None]] = {}
    for r in records:
        s = r.source
        seen.setdefault(
            (s.document_id, s.document_revision),
            {
                "document_id": s.document_id,
                "document_revision": s.document_revision,
                "date": s.date,
                "url": s.url,
            },
        )
    return list(seen.values())


def _count_by_peripheral(records: list[ErrataRecord]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in records:
        counts[r.peripheral] = counts.get(r.peripheral, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def _entry(record: ErrataRecord) -> dict[str, Any]:
    entry = record.summary()
    if record.workaround.summary:
        entry["workaround"] = record.workaround.summary
    return entry
