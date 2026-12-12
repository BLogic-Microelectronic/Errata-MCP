"""Exceptions raised by the errata-guard core."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class ErrataGuardError(Exception):
    """Base class for all errata-guard errors."""


@dataclass(frozen=True, slots=True)
class ValidationProblem:
    """One problem found in a data file."""

    file: Path
    location: str  # JSON-pointer-like path inside the file, e.g. "/records/3/source/date"
    message: str

    def __str__(self) -> str:
        return f"{self.file}:{self.location or '/'}: {self.message}"


class DataValidationError(ErrataGuardError):
    """The data directory has files that break the schema or the cross-file rules."""

    def __init__(self, problems: list[ValidationProblem]):
        self.problems = problems
        lines = "\n".join(f"  - {p}" for p in problems[:50])
        more = f"\n  ... and {len(problems) - 50} more" if len(problems) > 50 else ""
        super().__init__(f"{len(problems)} data problem(s):\n{lines}{more}")


class UnknownChipError(ErrataGuardError, LookupError):
    """No chip group matches the given part number."""

    def __init__(self, part_number: str, known: list[str]):
        self.part_number = part_number
        self.known = known
        super().__init__(f"unknown chip {part_number!r}; known part numbers: {', '.join(known)}")


class AmbiguousChipError(ErrataGuardError, LookupError):
    """More than one chip group matches the given part number."""

    def __init__(self, part_number: str, candidates: list[str]):
        self.part_number = part_number
        self.candidates = candidates
        super().__init__(
            f"part number {part_number!r} matches several chip groups: {', '.join(candidates)}"
        )


class UnknownRevisionError(ErrataGuardError, LookupError):
    """The silicon revision is not defined for this chip."""

    def __init__(self, part_number: str, revision: str, known: list[str]):
        self.part_number = part_number
        self.revision = revision
        self.known = known
        super().__init__(
            f"unknown silicon revision {revision!r} for {part_number}; "
            f"known revisions: {', '.join(known)}"
        )


class ToolConflictError(ErrataGuardError):
    """An extension tried to register a tool name that is already taken."""
