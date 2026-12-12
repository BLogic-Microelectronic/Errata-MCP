"""The core MCP tools: list_chips, get_errata, get_workaround.

Answers are written for coding agents: short, structured, and every errata
entry carries its source document and link. Lookup failures come back as tool
errors whose message lists the valid choices, so the agent can retry.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

from mcp.server.mcpserver.exceptions import ToolError

from .errors import ErrataGuardError, UnknownRevisionError
from .loader import ErrataDataset, normalize_id_value
from .models import ChipInfo, ErrataRecord, IdEncoding, SiliconRevision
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


def _tool_errors(fn: F) -> F:
    """Turn expected lookup errors into MCP tool errors the agent can read."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except ErrataGuardError as exc:
            raise ToolError(str(exc)) from exc

    return wrapper  # type: ignore[return-value]


def make_core_tools(dataset: ErrataDataset) -> dict[str, Callable[..., dict[str, Any]]]:
    """Build the core tool functions bound to ``dataset``, keyed by tool name."""

    @_tool_errors
    def list_chips(vendor: str | None = None) -> dict[str, Any]:
        """List the chips errata-guard has errata for, with their silicon revisions.

        Use the part numbers shown here as the `chip` argument of get_errata.
        `revision_id` tells where software reads the revision value, and each
        revision's `id_value` is the value read there.
        """
        chips = dataset.chips(vendor)
        return {"chips": [_chip_view(c) for c in chips], "count": len(chips)}

    @_tool_errors
    def get_errata(
        chip: str,
        silicon_revision: str | None = None,
        peripheral: str | None = None,
    ) -> dict[str, Any]:
        """Known silicon errata for a chip, before you write code for it.

        chip: part number, e.g. "STM32F407VGT6" or "STM32F407".
        silicon_revision: revision name (e.g. "A") or the value read from the
          chip's revision register (e.g. "0x1000"). Leave empty if unknown:
          errata for every revision are returned and each entry lists the
          revisions it affects.
        peripheral: e.g. "adc", "i2c", "can". Vendor names such as "twai" or
          "uart" are accepted. Leave empty for all.

        Each entry has a one-line workaround; call get_workaround(id) for the
        steps and trigger conditions.
        """
        info = dataset.find_chip(chip)
        rev = _resolve(dataset, info, silicon_revision) if silicon_revision else None
        records = dataset.records_for_chip(
            info,
            silicon_revision=rev.name if rev else None,
            peripheral=peripheral,
        )
        out: dict[str, Any] = {
            "chip": {
                "vendor": info.vendor,
                "family": info.family,
                "part_numbers": list(info.part_numbers),
            },
            "silicon_revision": rev.name if rev else None,
            "peripheral": _peripheral_name(peripheral) if peripheral else None,
            "count": len(records),
            "errata": [_entry(r) for r in records],
        }
        notes = []
        if rev is None:
            notes.append(
                "No silicon revision given: all revisions are included. Read "
                f"{_revision_location(info)} to narrow the list."
            )
        if peripheral and not records:
            known = dataset.peripherals(info)
            notes.append(f"No errata for this peripheral. Peripherals with errata: {', '.join(known)}.")
        if any(r.partially_affected_revisions for r in records):
            notes.append(PARTIAL_NOTE)
        if any(r.workaround.handled_by for r in records):
            notes.append(HANDLED_BY_NOTE)
        if any(r.unverified_fields for r in records):
            notes.append(UNVERIFIED_NOTE)
        if notes:
            out["notes"] = notes
        return out

    @_tool_errors
    def get_workaround(errata_id: str) -> dict[str, Any]:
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
        if record.workaround.handled_by:
            notes.append(HANDLED_BY_NOTE)
        if record.vendor_ref:
            out["vendor_ref"] = record.vendor_ref
        if record.unverified_fields:
            out["unverified_fields"] = list(record.unverified_fields)
            notes.append(UNVERIFIED_NOTE)
        if notes:
            out["notes"] = notes
        return out

    return {
        "list_chips": list_chips,
        "get_errata": get_errata,
        "get_workaround": get_workaround,
    }


def _resolve(dataset: ErrataDataset, chip: ChipInfo, value: str) -> SiliconRevision:
    """Accept a revision name/alias or a value read from the chip."""
    try:
        return dataset.get_revision(chip, value)
    except UnknownRevisionError:
        rev = dataset.resolve_revision(chip, value)
        if rev is not None:
            return rev
        m = chip.revision_map
        if m.id_encoding is IdEncoding.MAJOR_MINOR_MXX and normalize_id_value(value, m.id_encoding) is None:
            raise ToolError(
                f"revision value {value!r} is ambiguous: {_revision_location(chip)} values "
                "are M*100+X (301 = v3.1), and values below 100 may be a major number only. "
                f"Give the revision name instead: {', '.join(r.name for r in chip.revisions)}"
            ) from None
        raise


def _peripheral_name(name: str) -> str:
    n = name.strip().lower()
    return canonical_peripheral(n) or n


def _revision_location(chip: ChipInfo) -> str:
    ids = chip.revision_map.id_source
    return f"{ids.location}.{ids.field}"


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
    if m.unverified_fields:
        view["unverified_fields"] = list(m.unverified_fields)
    return view


def _entry(record: ErrataRecord) -> dict[str, Any]:
    entry = record.summary()
    if record.workaround.summary:
        entry["workaround"] = record.workaround.summary
    return entry
