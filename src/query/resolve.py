"""Chip and revision resolution, kept here for imports written before P12.

The code moved to ``mcu_errata_mcp.core.resolve`` so that the core tools resolve
chips and revisions the same way as the query tools (SCHEMA_PROPOSALS.md P12).
"""

from mcu_errata_mcp.core.resolve import (
    DEFAULT_KNOWN_SERIES,
    ESPRESSIF_SERIES,
    AmbiguousRevisionError,
    ChipNotCoveredError,
    ChipsInText,
    chips_in_text,
    record_applies_to_part,
    resolve_chip,
    resolve_revision,
    uses_version_ids,
)

__all__ = [
    "DEFAULT_KNOWN_SERIES",
    "ESPRESSIF_SERIES",
    "AmbiguousRevisionError",
    "ChipNotCoveredError",
    "ChipsInText",
    "chips_in_text",
    "record_applies_to_part",
    "resolve_chip",
    "resolve_revision",
    "uses_version_ids",
]
