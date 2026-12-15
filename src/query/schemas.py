"""Shapes of the query tools' answers, published to clients as ``outputSchema``.

The MCP server builds each tool's ``outputSchema`` from its return annotation
and fills ``structuredContent`` by validating the answer against it. A key that
is not declared here would be dropped from ``structuredContent`` without an
error, so every key the tools write must be listed (tests/query/test_schemas.py
checks that the structured answer equals the full answer).
"""

from __future__ import annotations

from typing import Literal, NotRequired

from typing_extensions import TypedDict

# The values of mcu_errata_mcp.core.models.Detectability, WorkaroundStatus and
# Impact (a test checks that they stay equal).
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


class ChipFamilyRef(TypedDict):
    family: str
    part_numbers: list[str]


class HandledBy(TypedDict):
    """Software that applies the workaround itself, from a given release."""

    component: str
    since: NotRequired[str]
    note: NotRequired[str]


class Workaround(TypedDict):
    status: WorkaroundStatus
    summary: NotRequired[str]
    steps: NotRequired[list[str]]
    handled_by: NotRequired[list[HandledBy]]


class SourceDocument(TypedDict):
    document_id: str
    document_revision: str
    date: str | None  # YYYY-MM-DD, YYYY-MM, or None for an undated document (v0.4)
    title: str


class ErratumEntry(TypedDict):
    """One erratum in a check_before_coding answer, with its full workaround."""

    id: str
    title: str
    peripheral: str
    match: str
    affected_silicon_revisions: list[str]
    affects_all_revisions: bool
    fixed_in_revision: str | None
    detectability: Detectability
    description: str
    trigger_conditions: list[str]
    workaround: Workaround
    source: str
    source_url: str
    impact: NotRequired[Impact]
    date_code: NotRequired[DateCode]
    partially_affected_revisions: NotRequired[list[str]]
    partially_affected_note: NotRequired[str | None]
    partially_affected_at_this_revision: NotRequired[bool]
    vendor_ref: NotRequired[str]
    unverified_fields: NotRequired[list[str]]
    reference_only: NotRequired[bool]


class NotAffectingEntry(TypedDict):
    id: str
    affected_silicon_revisions: list[str]
    fixed_in_revision: str | None


class CheckBeforeCodingAnswer(TypedDict):
    """Answer of check_before_coding."""

    chip: ChipRef
    peripheral: str
    peripheral_read_as: NotRequired[list[str]]
    silicon_revision: str | None
    count: int
    errata: list[ErratumEntry]
    not_affecting_this_revision: NotRequired[list[NotAffectingEntry]]
    notes: list[str]
    sources: list[SourceDocument]


class SearchResult(TypedDict):
    """One erratum in a search_errata answer; get_workaround(id) gives the steps."""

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
    chip: ChipFamilyRef
    vendor_ref: NotRequired[str]
    reference_only: NotRequired[bool]
    workaround: NotRequired[str]


class SearchErrataAnswer(TypedDict):
    """Answer of search_errata."""

    query: str
    chip: ChipRef | None
    count: int
    results: list[SearchResult]
    notes: NotRequired[list[str]]
