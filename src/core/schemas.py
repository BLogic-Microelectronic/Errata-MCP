"""Shapes of the core tools' answers, published to clients as ``outputSchema``.

The MCP server builds each tool's ``outputSchema`` from its return annotation,
so a client can see every field of an answer before it calls the tool. Every key
the tools in ``tools.py`` write must be declared here:
tests/core/test_core_schemas.py calls the tools on the bundled data and checks
each answer against these types.
"""

from __future__ import annotations

from typing import Literal, NotRequired

from typing_extensions import TypedDict

# The values of models.Detectability, WorkaroundStatus, Impact and IdEncoding
# (a test checks that they stay equal).
Detectability = Literal["static", "revision_check", "documentation_only"]
WorkaroundStatus = Literal["available", "partial", "none", "not_summarized"]
Impact = Literal[
    "data_corruption",
    "hang_or_reset",
    "functional",
    "performance",
    "security",
    "cosmetic",
    "hardware_damage",
]
IdEncoding = Literal["raw", "major_minor_mxx", "build_code_letter"]


# "from" is a Python keyword, so this TypedDict uses the functional form.
DateCode = TypedDict(
    "DateCode",
    {
        "format": str,
        "from": NotRequired[str],
        "before": NotRequired[str],
        "through": NotRequired[str],
        "also": NotRequired[list[str]],
        "note": NotRequired[str],
    },
)


class ChipRef(TypedDict):
    """The chip group an answer is about."""

    vendor: str
    family: str
    part_numbers: list[str]


class Revision(TypedDict):
    """One silicon revision and the value software reads for it."""

    name: str
    id_value: str | None
    aliases: NotRequired[list[str]]
    other_id_values: NotRequired[list[str]]
    notes: NotRequired[str]


class ChipView(TypedDict):
    """One chip group in a list_chips answer."""

    vendor: str
    family: str
    part_numbers: list[str]
    revision_id: str
    revisions: list[Revision]
    errata_count: int
    source: str
    source_url: str
    id_encoding: NotRequired[IdEncoding]
    excluded_part_prefixes: NotRequired[list[str]]
    device_id: NotRequired[str]
    id_value_source: NotRequired[str]
    id_value_source_url: NotRequired[str]
    unverified_fields: NotRequired[list[str]]


class ChipShortView(TypedDict):
    """One chip group in an unfiltered list_chips answer (no revisions or source)."""

    vendor: str
    family: str
    part_numbers: list[str]
    errata_count: int


class ListChipsAnswer(TypedDict):
    """Answer of list_chips."""

    chips: list[ChipView | ChipShortView]
    count: int
    offset: int
    next_offset: NotRequired[int]
    notes: NotRequired[list[str]]


class HandledBy(TypedDict):
    """Software that applies the workaround itself, from a given release."""

    component: str
    since: NotRequired[str]
    note: NotRequired[str]


class ErratumEntry(TypedDict):
    """One erratum in a get_errata answer with a peripheral, or for a chip with few errata."""

    id: str
    title: str
    peripheral: str
    affected_silicon_revisions: list[str]
    fixed_in_revision: str | None
    detectability: Detectability
    workaround_status: WorkaroundStatus
    source: str
    source_url: str
    partially_affected_revisions: NotRequired[list[str]]
    partially_affected_note: NotRequired[str | None]
    impact: NotRequired[Impact]
    date_code: NotRequired[DateCode]
    handled_by: NotRequired[list[HandledBy]]
    unverified_fields: NotRequired[list[str]]
    reference_only: NotRequired[bool]
    workaround: NotRequired[str]


class ShortErratumEntry(TypedDict):
    """One erratum in a get_errata answer for a chip with many errata and no peripheral.

    get_workaround(id) gives the rest; the source document is listed once in
    ``documents`` and the entry keeps only its section.
    """

    id: str
    title: str
    peripheral: str
    affected_silicon_revisions: list[str]
    workaround_status: WorkaroundStatus
    section: str
    partially_affected_revisions: NotRequired[list[str]]
    handled_by: NotRequired[list[HandledBy]]
    impact: NotRequired[Impact]
    date_code: NotRequired[DateCode]
    unverified_fields: NotRequired[list[str]]
    reference_only: NotRequired[bool]


class DocumentRef(TypedDict):
    document_id: str
    document_revision: str
    date: str | None  # YYYY-MM-DD, YYYY-MM, or None for an undated document (v0.4)
    url: str


class GetErrataAnswer(TypedDict):
    """Answer of get_errata."""

    chip: ChipRef
    silicon_revision: str | None
    peripheral: str | None
    count: int
    errata: list[ErratumEntry | ShortErratumEntry]
    by_peripheral: NotRequired[dict[str, int]]
    documents: NotRequired[list[DocumentRef]]
    notes: NotRequired[list[str]]


class Workaround(TypedDict):
    status: WorkaroundStatus
    summary: NotRequired[str]
    steps: NotRequired[list[str]]
    handled_by: NotRequired[list[HandledBy]]


class SourceCitation(TypedDict):
    citation: str
    url: str
    document_id: str
    document_revision: str
    date: str | None  # YYYY-MM-DD, YYYY-MM, or None for an undated document (v0.4)
    section: str
    archive_url: NotRequired[str]


class GetWorkaroundAnswer(TypedDict):
    """Answer of get_workaround."""

    id: str
    title: str
    chip: ChipRef
    peripheral: str
    affected_silicon_revisions: list[str]
    fixed_in_revision: str | None
    description: str
    trigger_conditions: list[str]
    workaround: Workaround
    detectability: Detectability
    source: SourceCitation
    partially_affected_revisions: NotRequired[list[str]]
    partially_affected_note: NotRequired[str | None]
    impact: NotRequired[Impact]
    date_code: NotRequired[DateCode]
    vendor_ref: NotRequired[str]
    unverified_fields: NotRequired[list[str]]
    reference_only: NotRequired[bool]
    notes: NotRequired[list[str]]
