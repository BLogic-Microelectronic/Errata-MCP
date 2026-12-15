"""Turn what an agent knows about its chip into a chip group and a silicon revision.

Used by the core tools (get_errata) and by the query layer, so that every tool
reads a chip name or a revision the same way (SCHEMA_PROPOSALS.md P12).

Agents name chips loosely ("ESP32-S3", "esp32s3", "ESP32-S3-WROOM-1",
"STM32F407VGT6") and revisions in whatever form their tools print ("v3.1",
"3.1", ESP-IDF's 301, STM32 REV_ID "0x1001", revision letter "Z"). This module
maps all of these onto the core data set without guessing: anything ambiguous
is an error that lists the valid choices.

On top of ``ErrataDataset.find_chips`` (most specific match first, revision-map
``excluded_part_prefixes`` applied) this resolver:

1. accepts an exact series name ("ESP32-S3", "esp32s3");
2. drops a candidate when the query starts with a longer, different series name
   (another group in the data, or a known vendor series not in the data), and
   says so: a known series without data is reported as such, not answered
   with ESP32 errata, even where no revision map excludes it (the source names
   new series before their documents arrive);
3. among the rest, prefers the most specific pattern.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import lru_cache

from .errors import AmbiguousChipError, UnknownChipError, UnknownRevisionError
from .loader import ErrataDataset, match_specificity, part_matches
from .models import ChipInfo, ErrataRecord, IdEncoding, SiliconRevision

# Espressif chip series that share the "ESP32" prefix. Source: the
# idf_target_to_chip_series table in espressif/esp-chip-errata docs/conf_common.py
# (commit 27c97ff8), which lists every series with an errata document.
# Used only to *reject* queries for series that are not in the data.
ESPRESSIF_SERIES: tuple[str, ...] = (
    "ESP32",
    "ESP32-S2",
    "ESP32-S3",
    "ESP32-S31",
    "ESP32-C2",
    "ESP32-C3",
    "ESP32-C5",
    "ESP32-C6",
    "ESP32-C61",
    "ESP32-H2",
    "ESP32-P4",
    "ESP8684",
)

DEFAULT_KNOWN_SERIES: Mapping[str, tuple[str, ...]] = {"espressif": ESPRESSIF_SERIES}

_VERSION_ID = re.compile(r"^v?[0-9]+\.[0-9]+$", re.IGNORECASE)
_ECO_NUMBER = re.compile(r"\bECO\s*-?\s*V?\s*[0-9]+\b", re.IGNORECASE)
_VERSION_IN_TEXT = re.compile(r"(?<![\w.])[vV]?([0-9]+)\.([0-9]+)(?![\w.])")
_REV_PREFIX = re.compile(
    r"^(?:silicon\s+|chip\s+)?(?:rev(?:ision)?\.?\s*)", re.IGNORECASE
)


class ChipNotCoveredError(UnknownChipError):
    """The query names a known series that has no errata data here."""

    def __init__(self, part_number: str, series: str, known: list[str]):
        super().__init__(part_number, known)
        self.series = series
        self.args = (
            (
                f"{part_number!r} is the {series} series, which mcu-errata-mcp has no errata data for "
                f"(it is not the same chip as a shorter-named series, so do not use their errata). "
                + (
                    f"Known part numbers: {', '.join(known)}"
                    if len(known) <= self.MAX_LISTED
                    else f"list_chips lists the {len(known)} chip names that have data."
                )
            ),
        )


class FamilyNameError(UnknownChipError):
    """The query names a whole chip family ("STM32F4"), not one part.

    Errata differ between the chip groups of a family, so the core does not
    pick one; the message lists the groups that have data.
    """

    def __init__(
        self, part_number: str, family: str, groups: list[str], known: list[str]
    ):
        super().__init__(part_number, known)
        self.family = family
        self.groups = groups
        self.args = (
            (
                f"unknown chip {part_number!r}: it names the {family} family, not one part, and "
                f"errata differ between its chip groups: {', '.join(groups)}. "
                "Give the full part number from the package marking or the device id read from the chip."
            ),
        )


class AmbiguousRevisionError(UnknownRevisionError):
    """A revision value that could mean several revisions (e.g. a bare major number)."""

    def __init__(self, part_number: str, revision: str, known: list[str], reason: str):
        super().__init__(part_number, revision, known)
        self.reason = reason
        self.args = (
            (
                f"ambiguous silicon revision {revision!r} for {part_number}: {reason}. "
                f"Known revisions: {', '.join(known)}"
            ),
        )


class EcoRevisionError(AmbiguousRevisionError):
    """An Espressif ECO number ("ECO3") given where a vM.X revision is needed.

    Espressif's chip identification document says the vM.X scheme replaces the
    older ECO numbers but gives no table from one to the other, so mcu-errata-mcp
    does not convert them.
    """

    def __init__(self, part_number: str, revision: str, known: list[str]):
        super().__init__(
            part_number,
            revision,
            known,
            "this is an ECO number; Espressif's vM.X revision scheme replaces ECO numbers "
            "and its documents give no table between the two, so it is not converted here. "
            "Give the vM.X revision instead, as esptool prints it ('revision v3.1') "
            "or as ESP-IDF reports it (esp_chip_info().revision, e.g. 301 for v3.1)",
        )


class UnconfirmedRevisionError(UnknownRevisionError):
    """A value read from the chip that matches no revision, on a chip where some
    revisions have no confirmed value in the source: the chip may be one of those."""

    def __init__(
        self, part_number: str, revision: str, known: list[str], unconfirmed: list[str]
    ):
        super().__init__(part_number, revision, known)
        self.unconfirmed = unconfirmed
        self.args = (
            (
                f"silicon revision {revision!r} matches no confirmed value for {part_number}. "
                f"Revisions {', '.join(unconfirmed)} have no confirmed register value in the "
                "source document, so the chip may be one of them. Give the revision name "
                "from the package marking, or leave silicon_revision empty to get the errata "
                f"for every revision. Known revisions: {', '.join(known)}"
            ),
        )


class SharedRevisionValueError(AmbiguousRevisionError):
    """A value read from the chip that the source document gives to several
    revisions (ES0182 Table 2: revisions Y and 4 both read REV_ID 0x100F).

    ``candidates`` are the revision names, oldest first. ``same_errata`` is True
    when the data lists exactly the same errata for each of them, so an answer
    for one is an answer for all; ``read_revision`` then answers instead of
    raising.
    """

    def __init__(
        self,
        part_number: str,
        revision: str,
        known: list[str],
        candidates: list[str],
        same_errata: bool,
        errata_counts: Mapping[str, int],
    ):
        names = _join(candidates, "and")
        if same_errata:
            detail = (
                f"the data lists the same errata for {names}, so leave silicon_revision "
                "empty or give either name"
            )
        else:
            counts = ", ".join(f"{n}: {errata_counts[n]}" for n in candidates)
            detail = (
                f"their errata differ ({counts}), so give the revision name from the "
                "package marking"
            )
        super().__init__(
            part_number,
            revision,
            known,
            f"the source document gives revisions {names} the same value, so the value "
            f"alone cannot tell them apart; {detail}",
        )
        self.candidates = list(candidates)
        self.same_errata = same_errata
        self.errata_counts = dict(errata_counts)


@dataclass(frozen=True)
class RevisionReading:
    """A revision as read from what an agent gave (see ``read_revision``).

    ``revision`` is the one to filter errata by. ``label`` is what to show:
    the revision name, or "Y or 4" when a shared register value could mean
    several revisions that have the same errata. ``note`` says so in that case.
    """

    revision: SiliconRevision
    label: str
    note: str | None = None


def read_revision(
    dataset: ErrataDataset, chip: ChipInfo, value: str | int
) -> RevisionReading:
    """``resolve_revision``, but a register value shared by several revisions
    with the same errata is answered rather than raised: the errata are the
    same whichever revision the chip is. Shared values whose revisions have
    different errata still raise SharedRevisionValueError."""
    try:
        rev = resolve_revision(dataset, chip, value)
    except SharedRevisionValueError as exc:
        if not exc.same_errata:
            raise
        first = dataset.get_revision(chip, exc.candidates[0])
        source = chip.revision_map.source
        return RevisionReading(
            first,
            _join(exc.candidates, "or"),
            f"{str(value).strip()} is the {chip.revision_map.id_source.field} of revisions "
            f"{_join(exc.candidates, 'and')} ({source.document_id} {source.section}); "
            "the data lists the same "
            "errata for each, so this answer holds whichever one the chip is.",
        )
    return RevisionReading(rev, rev.name)


def _join(names: list[str], word: str) -> str:
    return (
        names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {word} {names[-1]}"
    )


def _errata_ids(dataset: ErrataDataset, chip: ChipInfo, name: str) -> frozenset[str]:
    return frozenset(
        r.id for r in dataset.records_for_chip(chip, silicon_revision=name)
    )


_NOT_ALNUM = re.compile(r"[^A-Z0-9]")


# Chip lookup compacts every stored part pattern on every call; the patterns
# are few (a few thousand) and the queries repeat, so both helpers are cached.
@lru_cache(maxsize=1 << 16)
def _compact(text: str) -> str:
    return _NOT_ALNUM.sub("", text.upper())


@lru_cache(maxsize=1 << 16)
def _fixed(pattern: str) -> str:
    """The part of a stored pattern before its first wildcard 'x', upper-cased."""
    i = pattern.find("x")
    return (pattern if i < 0 else pattern[:i]).upper()


_DEVICE_ID_RE = re.compile(r"^(?:DEV(?:ICE)?[ _]?ID\s*[:=]?\s*)?0X([0-9A-F]+)$")


def _device_id_query(q: str) -> int | None:
    m = _DEVICE_ID_RE.match(q.strip())
    return int(m.group(1), 16) if m else None


def _norm_device_id(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(value, 16) if value.lower().startswith("0x") else int(value)
    except ValueError:
        return None


def _device_ids(chips: Iterable[ChipInfo]) -> list[str | None]:
    return [c.revision_map.device_id for c in chips]


def _family_names(family: str) -> set[str]:
    """Compact spellings of a family slug: "stm32f4" is "STM32F4" or "STM32F4XX"."""
    base = _compact(family.upper())
    return {base, base + "X", base + "XX"}


def resolve_chip(
    dataset: ErrataDataset,
    query: str,
    *,
    known_series: Mapping[str, Iterable[str]] = DEFAULT_KNOWN_SERIES,
) -> ChipInfo:
    """The one chip group ``query`` refers to.

    Raises UnknownChipError (or its subclass ChipNotCoveredError) when nothing
    matches, AmbiguousChipError when several groups match equally well.
    """
    q = query.strip().upper()
    if not q:
        raise UnknownChipError(query, dataset.known_part_numbers())
    chips = dataset.chips()

    # 0. A device id ("0x433", "DEV_ID 0x433"), as read from DBGMCU_IDCODE or
    #    FICR INFO.PART, picks the group whose revision map carries it. This
    #    settles part numbers that several groups share a prefix of.
    dev = _device_id_query(q)
    if dev is not None:
        by_id = [c for c in chips if _norm_device_id(c.revision_map.device_id) == dev]
        if len(by_id) == 1:
            return by_id[0]
        if len(by_id) > 1:
            raise AmbiguousChipError(query, [c.key for c in by_id], _device_ids(by_id))
        raise UnknownChipError(query, dataset.known_part_numbers())

    # 1. Exact series name (a part pattern without wildcards), ignoring case
    #    and separators: "esp32s3" is "ESP32-S3". The family slug alone is not
    #    enough: "stm32f4" names a family wider than the parts a map covers.
    cq = _compact(q)
    exact = [
        c
        for c in chips
        if any(_compact(p) == cq and "x" not in p for p in c.part_numbers)
    ]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        raise AmbiguousChipError(query, [c.key for c in exact], _device_ids(exact))

    # 2. Core pattern matching (most specific first, revision-map exclusions
    #    applied), then drop candidates shadowed by a longer series name the
    #    query starts with: a known series without data must not fall back to
    #    the "ESP32" group even where the data has no exclusion for it.
    candidates = dataset.find_chips(q)
    series = _longest_series(cq, chips, known_series)
    kept: list[tuple[ChipInfo, int]] = []
    for chip in candidates:
        best = max(
            len(_compact(_fixed(p))) for p in chip.part_numbers if part_matches(q, p)
        )
        own = {_compact(_fixed(p)) for p in chip.part_numbers}
        if series is None or len(_compact(series)) <= best or _compact(series) in own:
            kept.append((chip, best))

    if not kept:
        known = dataset.known_part_numbers()
        if series is not None and not any(
            _compact(_fixed(p)) == _compact(series)
            for c in chips
            for p in c.part_numbers
        ):
            raise ChipNotCoveredError(query, series, known)
        family = [c for c in chips if cq in _family_names(c.family)]
        if family:
            raise FamilyNameError(
                query, family[0].family, [c.key for c in family], known
            )
        raise UnknownChipError(query, known)

    # 3. Most specific pattern wins. On a tie, count every fixed character the
    #    query matched, the suffix after a wildcard too: "STM32L151C6-A" is the
    #    "STM32L151x6-A" group, not "STM32L151x6" (ES0224 and ES0125), and a
    #    query equal to a stored pattern names its group. A tie that remains is
    #    ambiguous.
    top = max(best for _, best in kept)
    winners = [c for c, best in kept if best == top]
    if len(winners) > 1:
        # A query that is one of the stored patterns ("STM32L151x6") names
        # that pattern's group.
        same = [c for c in winners if any(p.upper() == q for p in c.part_numbers)]
        if len(same) == 1:
            return same[0]
        full = {
            c.key: max(
                s for p in c.part_numbers if (s := match_specificity(q, p)) is not None
            )
            for c in winners
        }
        most = max(full.values())
        winners = [c for c in winners if full[c.key] == most]
    if len(winners) > 1:
        raise AmbiguousChipError(query, [c.key for c in winners], _device_ids(winners))
    return winners[0]


def record_applies_to_part(record: ErrataRecord, query: str, chip: ChipInfo) -> bool:
    """False if ``record`` covers only some parts of ``chip`` and ``query`` names another one.

    Example: an Ethernet erratum listed for STM32F407xx only, in the
    STM32F405xx/STM32F407xx group, does not apply to "STM32F405RG". A query too
    general to tell (an exact series name, or "nRF52840" for a record listed for
    "nRF52840-QIAA" only) keeps the record: the safe side.
    """
    if set(record.part_numbers) == set(chip.part_numbers):
        return True
    q = query.strip()
    if any(part_matches(q, p) or _leading_part_of(q, p) for p in record.part_numbers):
        return True
    return not any(part_matches(q, p) for p in chip.part_numbers)


def _leading_part_of(query: str, pattern: str) -> bool:
    """True if ``query`` is the start of ``pattern`` ("nRF52840" of "nRF52840-QIAA")."""
    q = query.upper()
    if not q or len(q) > len(pattern):
        return False
    return all(pattern[i] == "x" or pattern[i].upper() == q[i] for i in range(len(q)))


def _longest_series(
    compact_query: str,
    chips: Iterable[ChipInfo],
    known_series: Mapping[str, Iterable[str]],
) -> str | None:
    """The longest series name the query starts with.

    Series names come from the data's part patterns, the revision maps'
    ``excluded_part_prefixes`` and the vendor series lists.
    """
    names = {_fixed(p) for c in chips for p in c.part_numbers}
    names.update(
        x.upper() for c in chips for x in c.revision_map.excluded_part_prefixes
    )
    for listed in known_series.values():
        names.update(s.upper() for s in listed)
    hits = [n for n in names if n and compact_query.startswith(_compact(n))]
    return max(hits, key=lambda n: len(_compact(n)), default=None)


_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-]*")
_STEM = re.compile(r"[A-Z]+(?=[0-9])")


@dataclass(frozen=True)
class ChipsInText:
    """Chip names found among the words of a free-text query.

    ``found`` holds (word, chip group) for each word that names one covered
    chip group; ``errors`` holds the lookup error for each chip-like word that
    names no single covered group (a series without data, an unknown part, an
    ambiguous name).
    """

    found: tuple[tuple[str, ChipInfo], ...]
    errors: tuple[UnknownChipError | AmbiguousChipError, ...]

    @property
    def words(self) -> tuple[str, ...]:
        return tuple(w for w, _ in self.found)


def chips_in_text(
    dataset: ErrataDataset,
    text: str,
    *,
    known_series: Mapping[str, Iterable[str]] = DEFAULT_KNOWN_SERIES,
) -> ChipsInText:
    """The words of ``text`` that name a chip ("ESP32-S3", "stm32f407vg").

    A word counts as a chip name when it starts with a vendor stem from the data
    or the vendor series lists ("ESP" or "STM" followed by digits). Each such
    word goes through resolve_chip, so it is mapped the same way as the chip
    argument of a tool, and nothing is guessed.
    """
    stems = {
        m.group(0)
        for name in [
            *(p for c in dataset.chips() for p in c.part_numbers),
            *(s for listed in known_series.values() for s in listed),
        ]
        if (m := _STEM.match(_compact(name)))
    }
    found: list[tuple[str, ChipInfo]] = []
    errors: list[UnknownChipError | AmbiguousChipError] = []
    for word in dict.fromkeys(_WORD.findall(text)):
        m = _STEM.match(_compact(word))
        if not m or m.group(0) not in stems:
            continue
        try:
            found.append((word, resolve_chip(dataset, word, known_series=known_series)))
        except (UnknownChipError, AmbiguousChipError) as exc:
            errors.append(exc)
    return ChipsInText(tuple(found), tuple(errors))


# --------------------------------------------------------------------------- #
# Revisions
# --------------------------------------------------------------------------- #


def uses_version_ids(chip: ChipInfo) -> bool:
    """True if the chip's revisions are 'vM.X' versions (Espressif style).

    Either the revision map says ``id_encoding: major_minor_mxx`` (schema v0.2) or,
    for older maps, every revision value looks like 'vM.X'.
    """
    if chip.revision_map.id_encoding is IdEncoding.MAJOR_MINOR_MXX:
        return True
    values = [v for r in chip.revisions for v in r.id_values()]
    return bool(values) and all(_VERSION_ID.match(v) for v in values)


def resolve_revision(
    dataset: ErrataDataset, chip: ChipInfo, value: str | int
) -> SiliconRevision:
    """Map a revision as an agent may give it to the chip's canonical revision.

    Accepted, in order:
    - a revision name or alias ("v3.1", "Z", "B"), case-insensitive, optionally
      prefixed with "rev"/"revision";
    - the value read from the chip (STM32 REV_ID "0x1001"; "3.1" for v3.1);
    - for chips whose revisions are 'vM.X': ESP-IDF's integer form MXX
      (esp_chip_info_t.revision, efuse_hal_chip_revision(): 301 = v3.1).

    A bare integer below 100 on a 'vM.X' chip is rejected as ambiguous: older
    ESP-IDF releases reported only the major number.
    Raises UnknownRevisionError (or AmbiguousRevisionError) with the valid names.
    A register value that the source gives to several revisions raises
    SharedRevisionValueError, which names them; see also ``read_revision``.
    """
    part = ",".join(chip.part_numbers)
    known = [r.name for r in chip.revisions]
    text = str(value).strip()
    text = _REV_PREFIX.sub("", text).strip() or text

    try:
        return dataset.get_revision(chip, text)
    except UnknownRevisionError:
        pass

    if uses_version_ids(chip) and re.fullmatch(r"[0-9]+", text):
        number = int(text)
        if number < 100:
            raise AmbiguousRevisionError(
                part,
                str(value),
                known,
                "a bare number below 100 may be an old major-only revision; give it as vM.X "
                "(e.g. 'v3.1') or as ESP-IDF's MXX value (e.g. 301)",
            )
        text = f"v{number // 100}.{number % 100}"
        try:
            return dataset.get_revision(chip, text)
        except UnknownRevisionError:
            raise UnknownRevisionError(part, _shown(value, text), known) from None

    shared = dataset.revisions_for_id_value(chip, text)
    if len(shared) > 1:
        names = [r.name for r in shared]
        ids = {n: _errata_ids(dataset, chip, n) for n in names}
        raise SharedRevisionValueError(
            part,
            str(value),
            known,
            names,
            len(set(ids.values())) == 1,
            {n: len(v) for n, v in ids.items()},
        )
    if shared:
        return shared[0]

    # A line copied from a tool, e.g. esptool's "Chip is ESP32-D0WD-V3 (revision v3.1)":
    # use the one vM.X it contains. Two different versions are not guessed between.
    if uses_version_ids(chip):
        found = {f"v{a}.{b}" for a, b in _VERSION_IN_TEXT.findall(text)}
        if len(found) == 1:
            name = found.pop()
            try:
                return dataset.get_revision(chip, name)
            except UnknownRevisionError:
                raise UnknownRevisionError(part, _shown(value, name), known) from None
        if _ECO_NUMBER.search(text):
            raise EcoRevisionError(part, str(value), known)
    unconfirmed = [r.name for r in chip.revisions if r.id_value is None]
    if unconfirmed and _looks_like_register_value(text):
        raise UnconfirmedRevisionError(part, str(value), known, unconfirmed)
    raise UnknownRevisionError(part, str(value), known)


def _shown(value: str | int, read_as: str) -> str:
    """The value as the agent gave it, with how it was read when that differs."""
    given = str(value).strip()
    return given if given.lower() == read_as.lower() else f"{given} (= {read_as})"


def _looks_like_register_value(text: str) -> bool:
    """A hex or decimal number, as read from a revision register."""
    return bool(re.fullmatch(r"0[xX][0-9a-fA-F]+|[0-9]+", text))
