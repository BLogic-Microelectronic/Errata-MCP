"""Shared peripheral vocabulary (schema/peripherals.yaml).

Records store a canonical peripheral name; queries may use the canonical name
or any synonym, so ``canonical_peripheral("twai") == "can"``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType
from typing import Mapping

import yaml

from .schema import schema_dir

PERIPHERALS_FILE = "peripherals.yaml"
_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass(frozen=True, slots=True)
class PeripheralVocabulary:
    """Canonical peripheral names and the synonyms that map to them."""

    synonyms: Mapping[str, tuple[str, ...]]  # canonical -> synonyms

    @property
    def canonical_names(self) -> tuple[str, ...]:
        return tuple(sorted(self.synonyms))

    def canonical(self, name: str) -> str | None:
        """Canonical name for ``name`` (canonical or synonym), or None if unknown."""
        n = name.strip().lower()
        if n in self.synonyms:
            return n
        for canon, syns in self.synonyms.items():
            if n in syns:
                return canon
        return None

    def is_canonical(self, name: str) -> bool:
        return name in self.synonyms


def check_vocabulary(raw: object) -> list[str]:
    """Problems in a parsed peripherals.yaml (empty list when it is valid)."""
    if not isinstance(raw, dict) or not raw:
        return ["must be a non-empty mapping of canonical name -> list of synonyms"]
    problems: list[str] = []
    owner: dict[str, str] = {}
    for canon, syns in raw.items():
        if not isinstance(canon, str) or not _NAME_RE.match(canon):
            problems.append(f"{canon!r}: invalid name (lower case, [a-z][a-z0-9_]*)")
            continue
        if syns is None:
            syns = []
        if not isinstance(syns, list):
            problems.append(f"{canon}: synonyms must be a list")
            continue
        for s in syns:
            if not isinstance(s, str) or not _NAME_RE.match(s):
                problems.append(f"{canon}: invalid synonym {s!r}")
            elif s in raw:
                problems.append(f"{canon}: synonym {s!r} is also a canonical name")
            elif s in owner:
                problems.append(f"{canon}: synonym {s!r} already belongs to {owner[s]!r}")
            else:
                owner[s] = canon
    return problems


@lru_cache(maxsize=1)
def peripheral_vocabulary() -> PeripheralVocabulary:
    """The bundled vocabulary. Raises ValueError if the file is malformed."""
    path = schema_dir() / PERIPHERALS_FILE
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    problems = check_vocabulary(raw)
    if problems:
        raise ValueError(f"{PERIPHERALS_FILE}: " + "; ".join(problems))
    return PeripheralVocabulary(
        MappingProxyType({k: tuple(v or ()) for k, v in raw.items()})
    )


def canonical_peripheral(name: str) -> str | None:
    """Canonical peripheral name for a name or synonym, or None if not in the vocabulary."""
    return peripheral_vocabulary().canonical(name)
