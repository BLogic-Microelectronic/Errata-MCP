"""Typed, read-only views of the errata data.

These types are part of the public core interface (schema v0.2). The query layer
and any other extension should depend on them rather than on raw YAML.
Every object is immutable; ``to_dict()`` gives a JSON-ready dict.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Detectability(str, Enum):
    """How a tool can tell that code is exposed to an erratum."""

    STATIC = "static"
    REVISION_CHECK = "revision_check"
    DOCUMENTATION_ONLY = "documentation_only"


class WorkaroundStatus(str, Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    NONE = "none"
    # Reference-only records (schema v0.3) store no workaround: the source
    # document has to be read. Never written in data files.
    NOT_SUMMARIZED = "not_summarized"


class Impact(str, Enum):
    """Effect of an erratum, set only when the source document states it."""

    DATA_CORRUPTION = "data_corruption"
    HANG_OR_RESET = "hang_or_reset"
    FUNCTIONAL = "functional"
    PERFORMANCE = "performance"
    SECURITY = "security"
    COSMETIC = "cosmetic"
    HARDWARE_DAMAGE = "hardware_damage"


class IdEncoding(str, Enum):
    """How software reports a revision value (revision map ``id_encoding``)."""

    RAW = "raw"
    MAJOR_MINOR_MXX = "major_minor_mxx"
    BUILD_CODE_LETTER = "build_code_letter"


@dataclass(frozen=True, slots=True)
class SourceRef:
    """The vendor document a record or revision map was taken from."""

    document_id: str
    document_revision: str
    date: str | None  # ISO 8601, YYYY-MM-DD; v0.4 also YYYY-MM, or None when the document is undated
    url: str
    section: str
    title: str | None = None
    page: int | None = None
    archive_url: str | None = None
    document_aliases: tuple[str, ...] = ()

    def document_ids(self) -> tuple[str, ...]:
        """``document_id`` first, then any ``document_aliases`` (P17)."""
        return (self.document_id, *self.document_aliases)

    @property
    def date_precision(self) -> str:
        """'day' for YYYY-MM-DD, 'month' for YYYY-MM, 'none' for an undated document (v0.4)."""
        if self.date is None:
            return "none"
        return "month" if len(self.date) == 7 else "day"

    def citation(self) -> str:
        """Short human-readable citation, e.g. 'DOC-1 rev 3 (2024-01-31), section 2.1.4'."""
        text = (
            f"{self.document_id} rev {self.document_revision} ({self.date or 'undated'}), "
            f"section {self.section}"
        )
        if self.page is not None:
            text += f", page {self.page}"
        return text

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["document_aliases"] = list(self.document_aliases)
        out = _drop_none(d)
        out["date"] = self.date  # kept when None: the document prints no date (v0.4)
        return out


@dataclass(frozen=True, slots=True)
class HandledBy:
    """Software that already applies a workaround, as the source document says."""

    component: str
    since: str | None = None
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _drop_none(asdict(self))


@dataclass(frozen=True, slots=True)
class DateCode:
    """Which package date codes an erratum affects, when the document says so.

    A date code is the manufacturing week printed on the package (ST: YWW, the
    last digit of the year and the week). ``before`` is the first date code
    that is not affected; ``through`` is the last one that is. ``start`` (YAML
    ``from``) is the first affected one, for a closed range. ``also`` lists
    single date codes outside the range that are affected too.
    """

    format: str
    before: str | None = None
    through: str | None = None
    start: str | None = None
    also: tuple[str, ...] = ()
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _drop_none(
            {
                "format": self.format,
                "from": self.start,
                "before": self.before,
                "through": self.through,
                "also": list(self.also),
                "note": self.note,
            }
        )


@dataclass(frozen=True, slots=True)
class Workaround:
    status: WorkaroundStatus
    summary: str | None = None
    steps: tuple[str, ...] = ()
    handled_by: tuple[HandledBy, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return _drop_none(
            {
                "status": self.status.value,
                "summary": self.summary,
                "steps": list(self.steps),
                "handled_by": [h.to_dict() for h in self.handled_by],
            }
        )


@dataclass(frozen=True, slots=True)
class ErrataRecord:
    """One silicon erratum, as stored in data/<vendor>/<family>/*.yaml."""

    id: str
    vendor: str
    family: str
    part_numbers: tuple[str, ...]
    affected_silicon_revisions: tuple[str, ...]
    fixed_in_revision: str | None
    peripheral: str
    title: str
    description_summary: str
    trigger_conditions: tuple[str, ...]
    workaround: Workaround
    detectability: Detectability
    source: SourceRef
    vendor_ref: str | None = None
    unverified_fields: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    partially_affected_revisions: tuple[str, ...] = ()
    partially_affected_note: str | None = None
    impact: Impact | None = None
    date_code: DateCode | None = None
    # Schema v0.3: only facts and a link are stored. title, description_summary,
    # trigger_conditions, workaround and detectability are then filled by the
    # loader with fixed text that points to the source (see REFERENCE_ONLY_*).
    reference_only: bool = False

    def is_verified(self) -> bool:
        return not self.unverified_fields

    def affects(self, revision_name: str) -> bool:
        """True if this erratum lists ``revision_name`` (a canonical name) as affected.

        Revisions affected only in some batches count as affected (the safe answer).
        """
        return revision_name in self.affected_silicon_revisions

    def summary(self) -> dict[str, Any]:
        """Compact view for list answers to agents: enough to decide, with the source."""
        out: dict[str, Any] = {
            "id": self.id,
            "title": self.title,
            "peripheral": self.peripheral,
            "affected_silicon_revisions": list(self.affected_silicon_revisions),
            "fixed_in_revision": self.fixed_in_revision,
            "detectability": self.detectability.value,
            "workaround_status": self.workaround.status.value,
            "source": self.source.citation(),
            "source_url": self.source.url,
        }
        if self.partially_affected_revisions:
            out["partially_affected_revisions"] = list(self.partially_affected_revisions)
            out["partially_affected_note"] = self.partially_affected_note
        if self.impact is not None:
            out["impact"] = self.impact.value
        if self.date_code is not None:
            out["date_code"] = self.date_code.to_dict()
        if self.workaround.handled_by:
            out["handled_by"] = [h.to_dict() for h in self.workaround.handled_by]
        if self.unverified_fields:
            out["unverified_fields"] = list(self.unverified_fields)
        if self.reference_only:
            out["reference_only"] = True
        return out

    def to_dict(self) -> dict[str, Any]:
        """Full record, field names as in the YAML schema."""
        if self.reference_only:
            return _drop_none(
                {
                    "id": self.id,
                    "vendor_ref": self.vendor_ref,
                    "reference_only": True,
                    "vendor": self.vendor,
                    "family": self.family,
                    "part_numbers": list(self.part_numbers),
                    "affected_silicon_revisions": list(self.affected_silicon_revisions),
                    "fixed_in_revision": self.fixed_in_revision,
                    "peripheral": self.peripheral,
                    "source": self.source.to_dict(),
                    "unverified_fields": list(self.unverified_fields),
                    "tags": list(self.tags),
                },
                keep=("fixed_in_revision",),
            )
        return _drop_none(
            {
                "id": self.id,
                "vendor_ref": self.vendor_ref,
                "vendor": self.vendor,
                "family": self.family,
                "part_numbers": list(self.part_numbers),
                "affected_silicon_revisions": list(self.affected_silicon_revisions),
                "fixed_in_revision": self.fixed_in_revision,
                "partially_affected_revisions": list(self.partially_affected_revisions),
                "partially_affected_note": self.partially_affected_note,
                "peripheral": self.peripheral,
                "title": self.title,
                "description_summary": self.description_summary,
                "trigger_conditions": list(self.trigger_conditions),
                "workaround": self.workaround.to_dict(),
                "detectability": self.detectability.value,
                "impact": self.impact.value if self.impact else None,
                "date_code": self.date_code.to_dict() if self.date_code else None,
                "source": self.source.to_dict(),
                "unverified_fields": list(self.unverified_fields),
                "tags": list(self.tags),
            },
            keep=("fixed_in_revision",),
        )


@dataclass(frozen=True, slots=True)
class SiliconRevision:
    name: str
    id_value: str | None
    aliases: tuple[str, ...] = ()
    notes: str | None = None
    # More values that also read as this revision (P15): nRF52810 revision 1
    # is build code A, B or C depending on the package.
    other_id_values: tuple[str, ...] = ()

    def names(self) -> tuple[str, ...]:
        return (self.name, *self.aliases)

    def id_values(self) -> tuple[str, ...]:
        """``id_value`` followed by ``other_id_values``; empty when id_value is null."""
        if self.id_value is None:
            return ()
        return (self.id_value, *self.other_id_values)

    def to_dict(self) -> dict[str, Any]:
        return _drop_none(
            {
                "name": self.name,
                "id_value": self.id_value,
                "aliases": list(self.aliases),
                "other_id_values": list(self.other_id_values),
                "notes": self.notes,
            },
            keep=("id_value",),
        )


@dataclass(frozen=True, slots=True)
class IdSource:
    """Where software reads the revision value (register/eFuse and field)."""

    location: str
    field: str
    notes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _drop_none(asdict(self))


@dataclass(frozen=True, slots=True)
class RevisionMap:
    """Revision names and readable ID values for one group of parts."""

    vendor: str
    family: str
    part_numbers: tuple[str, ...]
    id_source: IdSource
    revisions: tuple[SiliconRevision, ...]
    source: SourceRef
    device_id: str | None = None
    unverified_fields: tuple[str, ...] = ()
    excluded_part_prefixes: tuple[str, ...] = ()
    id_encoding: IdEncoding = IdEncoding.RAW
    # v0.4: the document the id_values come from, when it is not ``source``.
    id_value_source: SourceRef | None = None

    def excludes(self, part: str) -> bool:
        """True if ``part`` (a query or a stored pattern) starts with an excluded prefix."""
        p = part.strip().upper()
        return any(p.startswith(x.upper()) for x in self.excluded_part_prefixes)

    def to_dict(self) -> dict[str, Any]:
        return _drop_none(
            {
                "vendor": self.vendor,
                "family": self.family,
                "part_numbers": list(self.part_numbers),
                "excluded_part_prefixes": list(self.excluded_part_prefixes),
                "device_id": self.device_id,
                "id_source": self.id_source.to_dict(),
                "id_encoding": self.id_encoding.value,
                "revisions": [r.to_dict() for r in self.revisions],
                "source": self.source.to_dict(),
                "id_value_source": self.id_value_source.to_dict() if self.id_value_source else None,
                "unverified_fields": list(self.unverified_fields),
            }
        )


@dataclass(frozen=True, slots=True)
class ChipInfo:
    """A chip group as the server exposes it: one revision map plus its errata count."""

    vendor: str
    family: str
    part_numbers: tuple[str, ...]
    revision_map: RevisionMap = field(repr=False)
    errata_count: int = 0

    @property
    def revisions(self) -> tuple[SiliconRevision, ...]:
        return self.revision_map.revisions

    @property
    def key(self) -> str:
        """Stable key for this chip group, e.g. 'st/stm32f4/STM32F405xx,STM32F407xx'."""
        return f"{self.vendor}/{self.family}/{','.join(self.part_numbers)}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "vendor": self.vendor,
            "family": self.family,
            "part_numbers": list(self.part_numbers),
            "revisions": [r.name for r in self.revisions],
            "errata_count": self.errata_count,
            "revision_source": self.revision_map.source.citation(),
            "revision_source_url": self.revision_map.source.url,
        }


def _drop_none(d: dict[str, Any], keep: tuple[str, ...] = ()) -> dict[str, Any]:
    """Drop None values and empty lists, except keys in ``keep`` (meaningful nulls)."""
    return {k: v for k, v in d.items() if k in keep or (v is not None and v != [])}
