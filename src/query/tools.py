"""The query layer's MCP tools: check_before_coding and search_errata.

Both return compact, structured answers for coding agents. Every erratum in an
answer carries its source citation and link, and its unverified fields.
Lookup problems (unknown chip, unknown revision) come back as tool errors that
list the valid choices, so the agent can retry with a correct value.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from functools import wraps
from typing import Any, TypeVar

from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import (
    ChipInfo,
    ErrataDataset,
    ErrataRecord,
    McuErrataMcpError,
    SiliconRevision,
)
from mcu_errata_mcp.core.resolve import (
    DEFAULT_KNOWN_SERIES,
    ChipNotCoveredError,
    chips_in_text,
    read_revision,
    record_applies_to_part,
    resolve_chip,
)

from .peripherals import expand_name, match_kind
from .ranking import sort_key
from .schemas import CheckBeforeCodingAnswer, SearchErrataAnswer
from .search import peripheral_only_matches, search

F = TypeVar("F", bound=Callable[..., Any])

UNVERIFIED_NOTE = (
    "Fields listed in unverified_fields could not be confirmed from the source document; "
    "check the cited section before relying on them."
)
REVISION_MAP_UNVERIFIED_NOTE = (
    "Part of this chip's revision table could not be confirmed from the source document "
    "(revision map unverified_fields: revisions); check the cited table before relying on a "
    "revision-to-value pairing."
)
PARTIAL_NOTE = (
    "Some errata affect revision {rev} only in some production batches "
    "(partially_affected_note says which); apply the workaround unless you know the batch is unaffected."
)
HANDLED_BY_NOTE = (
    "workaround.handled_by names software (e.g. esp-idf) that applies the workaround from a given "
    "release; if you use that software at or above that release, keep its default and do not "
    "re-implement it, but still cite the erratum."
)
DATE_CODE_NOTE = (
    "Errata with date_code affect only parts with those package date codes (the "
    "manufacturing week printed on the chip). Ask the user for the date code on "
    "the package; if it is unknown, treat the part as affected."
)
REFERENCE_ONLY_NOTE = (
    "Entries with reference_only store only the erratum id, revisions and a link, with no "
    "summary or workaround; read the cited section of the source document before writing "
    "code for that peripheral, and cite the erratum id in a comment."
)
APPLY_NOTE = (
    "Apply each workaround that fits your code and add a comment next to it naming the "
    "errata id and source, e.g. '// Workaround for <id> (<source>)'."
)
NO_REVISION_NOTE = (
    "Silicon revision not given: errata for every revision are listed, and each entry says "
    "which revisions it affects (affects_all_revisions). Pass silicon_revision to narrow the "
    "list; read it from {where}."
)


def _tool_errors(fn: F) -> F:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except McuErrataMcpError as exc:
            raise ToolError(str(exc)) from exc

    return wrapper  # type: ignore[return-value]


def make_query_tools(
    dataset: ErrataDataset,
    *,
    known_series: Mapping[str, tuple[str, ...]] = DEFAULT_KNOWN_SERIES,
) -> dict[str, Callable[..., Any]]:
    """Build the query tool functions bound to ``dataset``, keyed by tool name."""

    @_tool_errors
    def check_before_coding(
        chip: str,
        peripheral: str,
        silicon_revision: str | int | None = None,
    ) -> CheckBeforeCodingAnswer:
        """Call this BEFORE writing or changing code that uses a peripheral of a microcontroller.

        Returns the known silicon errata (vendor-acknowledged hardware bugs) that can
        affect that peripheral on that chip, most important first, each with trigger
        conditions, workaround steps and the vendor source to cite.

        chip: part number or series, e.g. "ESP32-S3", "esp32c3", "STM32F407VG".
        peripheral: block you are coding for, e.g. "adc", "uart", "i2c", "can"/"twai",
          "pwm"/"ledc", "gpio". Synonyms are understood, and so are compound names such
          as ESP-IDF's "adc_continuous" or "esp_sleep" (the answer says how they were read).
        silicon_revision: if known, e.g. "v3.1", ESP-IDF's 301, esptool's line "Chip is
          ESP32-D0WD-V3 (revision v3.1)", STM32 REV_ID "0x1001" or revision letter "Z",
          Nordic build code "QIAA-F00" or FICR INFO.VARIANT "AAF0".
          Leave empty if unknown.

        Apply the workarounds in your code and add a comment citing the errata id.
        """
        info = resolve_chip(dataset, chip, known_series=known_series)
        if not peripheral.strip():
            known = dataset.peripherals(info)
            raise ToolError(
                "peripheral is required: name the block you are coding for. Peripherals with "
                f"errata on this chip: {', '.join(known) if known else 'none'}."
            )
        reading = (
            read_revision(dataset, info, silicon_revision)
            if silicon_revision not in (None, "")
            else None
        )
        rev = reading.revision if reading else None
        words, read_as = expand_name(peripheral)

        matched: list[tuple[ErrataRecord, str]] = []
        not_affecting: list[ErrataRecord] = []
        other_parts: list[ErrataRecord] = []
        for record in dataset.records_for_chip(info):
            kind = match_kind(record, words)
            if kind is None:
                continue
            if not record_applies_to_part(record, chip, info):
                other_parts.append(record)
                continue
            if rev is not None and not record.affects(rev.name):
                not_affecting.append(record)
                continue
            matched.append((record, kind))
        matched.sort(
            key=lambda rk: sort_key(
                rk[0], match=rk[1], chip=info, revision_known=rev is not None
            )
        )

        out: dict[str, Any] = {
            "chip": _chip_ref(info),
            "peripheral": peripheral.strip().lower(),
            **({"peripheral_read_as": list(read_as)} if read_as else {}),
            "silicon_revision": reading.label if reading else None,
            "count": len(matched),
            "errata": [_entry(r, kind, info, rev) for r, kind in matched],
        }
        notes: list[str] = []
        if reading and reading.note:
            notes.append(reading.note)
        if read_as:
            notes.append(
                f"'{peripheral.strip()}' is not a peripheral name mcu-errata-mcp knows; it was "
                f"read as {', '.join(read_as)}. Call again with another name if that is wrong."
            )
        if matched:
            notes.append(APPLY_NOTE)
        else:
            notes.append(
                _none_found_note(dataset, info, peripheral, rev, not_affecting)
            )
        if not_affecting:
            out["not_affecting_this_revision"] = [
                {
                    "id": r.id,
                    "affected_silicon_revisions": list(r.affected_silicon_revisions),
                    "fixed_in_revision": r.fixed_in_revision,
                }
                for r in sorted(not_affecting, key=lambda r: r.id)
            ]
        if rev is None and matched:
            notes.append(NO_REVISION_NOTE.format(where=_revision_location(info)))
        if any(r.unverified_fields for r, _ in matched):
            notes.append(UNVERIFIED_NOTE)
        if any(r.reference_only for r, _ in matched):
            notes.append(REFERENCE_ONLY_NOTE)
        if any(r.date_code for r, _ in matched):
            notes.append(DATE_CODE_NOTE)
        if other_parts:
            parts = sorted({p for r in other_parts for p in r.part_numbers})
            notes.append(
                f"{len(other_parts)} errata for '{peripheral.strip()}' in this chip group apply "
                f"only to {', '.join(parts)}, not to {chip.strip()}; they are left out."
            )
        if "revisions" in info.revision_map.unverified_fields:
            notes.append(REVISION_MAP_UNVERIFIED_NOTE)
        if rev is not None and rev.notes and not (reading and reading.note):
            notes.append(f"Revision {rev.name}: {rev.notes}")
        if rev is not None and any(
            rev.name in r.partially_affected_revisions for r, _ in matched
        ):
            notes.append(PARTIAL_NOTE.format(rev=rev.name))
        if any(r.workaround.handled_by for r, _ in matched):
            notes.append(HANDLED_BY_NOTE)
        out["notes"] = notes
        out["sources"] = _sources(dataset, info)
        return out  # type: ignore[return-value]

    @_tool_errors
    def search_errata(
        query: str, chip: str | None = None, limit: int = 10
    ) -> SearchErrataAnswer:
        """Search errata by free text, e.g. "twai bus-off", "psram cache", "ADC DMA restart", or
        by an errata id, a vendor errata number such as "GPIO-3.14", or a document and
        section such as "ES0182 2.10.3" (a bare section works when chip is given).

        chip: optional part number or series to search only that chip's errata. A chip named
        in the query itself ("ESP32-S3 psram") is used the same way when chip is not given.
        limit: maximum number of results (1-50, default 10).
        Call get_workaround(id) for the full steps of a result.
        """
        limit = max(1, min(int(limit), 50))
        notes: list[str] = []
        part = chip
        info = resolve_chip(dataset, chip, known_series=known_series) if chip else None
        text = query
        if info is None:
            info, part, text, chip_notes = _chip_from_query(
                dataset, query, known_series
            )
            notes += chip_notes
        pool = (
            [
                r
                for r in dataset.records_for_chip(info)
                if record_applies_to_part(r, part, info)
            ]
            if info and part
            else list(dataset.records)
        )
        hits = search(pool, text, limit=limit, bare_section=info is not None)
        out: dict[str, Any] = {
            "query": query,
            "chip": _chip_ref(info) if info else None,
            "count": len(hits),
            "results": [_search_entry(h.record) for h in hits],
        }
        if not hits:
            notes.append(
                "No errata matched. Try fewer or different words (peripheral names such as "
                "'adc', 'uart', 'twai' work best), or call check_before_coding for one peripheral."
            )
        elif any(h.record.unverified_fields for h in hits):
            notes.append(UNVERIFIED_NOTE)
        if any(h.record.reference_only for h in hits):
            notes.append(REFERENCE_ONLY_NOTE)
        if any(h.record.date_code for h in hits):
            notes.append(DATE_CODE_NOTE)
        if hits and hits[0].score < 1000:
            names, left_out = peripheral_only_matches(pool, text, hits)
            if left_out:
                notes.append(_left_out_note(names, left_out))
        if notes:
            out["notes"] = notes
        return out  # type: ignore[return-value]

    return {"check_before_coding": check_before_coding, "search_errata": search_errata}


CHIP_FROM_QUERY_NOTE = (
    "The query names {word}, so only errata for that chip were searched; pass chip= to "
    "choose the chip yourself."
)
SEVERAL_CHIPS_NOTE = (
    "The query names several chips ({words}), so errata for every chip were searched. Pass "
    "chip= with one part number to search only that chip."
)
UNRESOLVED_CHIP_NOTE = (
    "{error}. Errata for every chip were searched; pass chip= with one of the known part "
    "numbers to search only that chip."
)


def _chip_from_query(
    dataset: ErrataDataset,
    query: str,
    known_series: Mapping[str, tuple[str, ...]],
) -> tuple[ChipInfo | None, str | None, str, list[str]]:
    """Use a chip named inside a search query as the chip filter.

    Returns (chip group, part word, query without the chip words, notes). A
    query that names only a series without data ("ESP32-C6 psram") raises the
    same error as the chip argument would: answering it with ESP32 errata
    would mislead. Several chips, or a chip-like word that names no single
    covered group, keep the search over every chip, with a note.
    """
    named = chips_in_text(dataset, query, known_series=known_series)
    groups = {c.key: c for _, c in named.found}
    if len(groups) == 1 and not named.errors:
        rest = query
        for word in named.words:
            rest = re.sub(
                rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9_\-])", " ", rest
            )
        if rest.strip():
            word = named.words[0]
            note = CHIP_FROM_QUERY_NOTE.format(word=repr(word))
            return next(iter(groups.values())), word, rest, [note]
        return None, None, query, []
    if not groups and named.errors:
        for exc in named.errors:
            if isinstance(exc, ChipNotCoveredError):
                raise exc
    if len(groups) > 1 or (groups and named.errors):
        words = [w for w, _ in named.found] + [e.part_number for e in named.errors]
        listed = ", ".join(repr(w) for w in dict.fromkeys(words))
        return None, None, query, [SEVERAL_CHIPS_NOTE.format(words=listed)]
    if named.errors:
        return None, None, query, [UNRESOLVED_CHIP_NOTE.format(error=named.errors[0])]
    return None, None, query, []


# --------------------------------------------------------------------------- #
# Answer pieces
# --------------------------------------------------------------------------- #


def _chip_ref(info: ChipInfo) -> dict[str, Any]:
    return {
        "vendor": info.vendor,
        "family": info.family,
        "part_numbers": list(info.part_numbers),
    }


def _entry(
    r: ErrataRecord, match: str, info: ChipInfo, rev: SiliconRevision | None = None
) -> dict[str, Any]:
    all_revs = [rev.name for rev in info.revisions]
    entry: dict[str, Any] = {
        "id": r.id,
        "title": r.title,
        "peripheral": r.peripheral,
        "match": match,
        "affected_silicon_revisions": list(r.affected_silicon_revisions),
        "affects_all_revisions": set(all_revs) <= set(r.affected_silicon_revisions),
        "fixed_in_revision": r.fixed_in_revision,
        "detectability": r.detectability.value,
        "description": r.description_summary,
        "trigger_conditions": list(r.trigger_conditions),
        "workaround": r.workaround.to_dict(),
        "source": r.source.citation(),
        "source_url": r.source.url,
    }
    if r.impact is not None:
        entry["impact"] = r.impact.value
    if r.date_code is not None:
        entry["date_code"] = r.date_code.to_dict()
    if r.partially_affected_revisions:
        entry["partially_affected_revisions"] = list(r.partially_affected_revisions)
        entry["partially_affected_note"] = r.partially_affected_note
        if rev is not None and rev.name in r.partially_affected_revisions:
            entry["partially_affected_at_this_revision"] = True
    if r.vendor_ref:
        entry["vendor_ref"] = r.vendor_ref
    if r.unverified_fields:
        entry["unverified_fields"] = list(r.unverified_fields)
    if r.reference_only:
        entry["reference_only"] = True
    return entry


def _search_entry(r: ErrataRecord) -> dict[str, Any]:
    entry = r.summary()
    entry["chip"] = {"family": r.family, "part_numbers": list(r.part_numbers)}
    if r.vendor_ref:
        entry["vendor_ref"] = r.vendor_ref
    if r.workaround.summary:
        entry["workaround"] = r.workaround.summary
    return entry


LEFT_OUT_LISTED = 5


def _left_out_note(names: list[str], left_out: list[ErrataRecord]) -> str:
    """Point to errata for the named peripheral that the other words filtered out."""
    which = " and ".join(repr(n) for n in names)
    ids = ", ".join(r.id for r in left_out[:LEFT_OUT_LISTED])
    more = len(left_out) - LEFT_OUT_LISTED
    listed = f"{ids} and {more} more" if more > 0 else ids
    noun = "erratum" if len(left_out) == 1 else "errata"
    return (
        f"{len(left_out)} more {noun} for {which} did not match the other words of the "
        f"query or did not fit the limit: {listed}. They may still explain the problem; "
        "check_before_coding lists every erratum for one peripheral on a chip."
    )


def _none_found_note(
    dataset: ErrataDataset,
    info: ChipInfo,
    peripheral: str,
    rev: SiliconRevision | None,
    not_affecting: list[ErrataRecord],
) -> str:
    if not_affecting:
        return (
            f"No errata for '{peripheral}' affect revision {rev.name if rev else '?'}; "
            f"{len(not_affecting)} affect other revisions (see not_affecting_this_revision)."
        )
    known = dataset.peripherals(info)
    return (
        f"No errata for '{peripheral}' on this chip in the documents listed under sources. "
        "This only means none are recorded there, not that the hardware is free of bugs. "
        f"Peripherals with errata: {', '.join(known) if known else 'none'}."
    )


def _revision_location(info: ChipInfo) -> str:
    ids = info.revision_map.id_source
    text = f"{ids.location} / {ids.field}"
    return f"{text} ({ids.notes})" if ids.notes else text


def _sources(dataset: ErrataDataset, info: ChipInfo) -> list[dict[str, str | None]]:
    """The documents this chip's answers come from (errata documents and revision map)."""
    seen: dict[tuple[str, str], dict[str, str | None]] = {}
    for src in [r.source for r in dataset.records_for_chip(info)] + [
        info.revision_map.source
    ]:
        key = (src.document_id, src.document_revision)
        if key not in seen:
            seen[key] = {
                "document_id": src.document_id,
                "document_revision": src.document_revision,
                "date": src.date,
                "title": src.title or src.document_id,
            }
    return list(seen.values())
