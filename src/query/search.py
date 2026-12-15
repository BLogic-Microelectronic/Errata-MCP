"""Free-text search over errata records.

Small and dependency-free: a plain scan of a few thousand records is fast enough.
A query is split into words; each word scores by where it is found (id, vendor
number, title, tags, peripheral, summary, triggers, workaround). Records that
contain more of the query words rank first, then by score. Peripheral words are
expanded with their synonyms, so "can bus-off" finds TWAI errata. Two adjacent
words that together name a peripheral ("spi flash", "brown out") count as one.

Two rules keep unrelated records out:

- a query word that names a peripheral ("i2c", "twai") must match: "I2C analog
  filter" does not return an ADC erratum that only mentions "analog";
- with several words, records matching fewer than half of them are dropped
  when better matches exist.

What the second rule drops for a named peripheral is still reported:
``peripheral_only_matches`` returns those records, and the search tool names
them in a note, because a symptom word the errata text lacks ("data lost")
does not rule the erratum out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from mcu_errata_mcp.core import ErrataRecord

from .peripherals import compact, expand_name, is_peripheral_word

_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can't",
        "do",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "the",
        "to",
        "when",
        "with",
        "which",
        "what",
        "does",
        "doesn't",
        "not",
        "issue",
        "issues",
        "bug",
        "bugs",
        "errata",
        "erratum",
        "problem",
    ]
)

# Peripheral names that are also common English words ("this can hang"). In
# free text they say nothing about the peripheral, so such a word matches only
# a record's peripheral or tags (CAN errata), never its prose, and is not
# required the way other peripheral words are.
_PROSE_WORDS = frozenset({"can"})

# Field weights: a hit in the title or tags says more than one in the long text.
_WEIGHTS = {"id": 4, "vendor_ref": 6, "title": 3, "tags": 3, "peripheral": 3, "body": 1}


@dataclass(frozen=True)
class Hit:
    record: ErrataRecord
    matched_words: int
    score: int


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9][a-z0-9_.\-]*", text.lower())
    return [w.strip(".-_") for w in words if w.strip(".-_") and w not in _STOPWORDS]


def query_terms(text: str) -> list[str]:
    """The query's words, with two adjacent words that together name a peripheral
    kept as one term ("spi flash", "usb otg", "brown out").

    Read apart, "spi flash" would be two peripherals that must both match, and
    "brown out" two plain words; read together they name one block. Duplicates
    are dropped, order kept.
    """
    words = tokenize(text)
    terms: list[str] = []
    i = 0
    while i < len(words):
        if i + 1 < len(words) and is_peripheral_word(words[i] + words[i + 1]):
            terms.append(f"{words[i]} {words[i + 1]}")
            i += 2
        else:
            terms.append(words[i])
            i += 1
    return list(dict.fromkeys(terms))


def _text_pattern(term: str) -> re.Pattern[str]:
    """Where ``term`` occurs in prose; a two-word term also matches "spi_flash"
    and "brown-out"."""
    parts = (re.escape(p) for p in term.split())
    return re.compile(r"(?<![a-z0-9])" + r"[\s_\-]*".join(parts))


def _fields(r: ErrataRecord) -> dict[str, str]:
    return {
        "id": r.id.lower(),
        "vendor_ref": (r.vendor_ref or "").lower(),
        "title": r.title.lower(),
        "tags": " ".join(r.tags).lower(),
        "peripheral": r.peripheral.lower(),
        "body": " ".join(
            [
                r.description_summary,
                *r.trigger_conditions,
                r.workaround.summary or "",
                *r.workaround.steps,
            ]
        ).lower(),
    }


def _word_hits(word: str, fields: dict[str, str], record: ErrataRecord) -> int:
    score = 0
    synonyms, _ = expand_name(word)
    if compact(record.peripheral) in synonyms:
        score += _WEIGHTS["peripheral"]
    if any(compact(t) in synonyms for t in record.tags):
        score += _WEIGHTS["tags"]
    if word in _PROSE_WORDS:
        return score
    pattern = _text_pattern(word)
    for name, text in fields.items():
        if name == "peripheral":
            continue
        if pattern.search(text):
            score += _WEIGHTS[name]
    return score


_SECTION_WORDS = re.compile(r"\b(?:section|sect|sec)\b\.?|§", re.IGNORECASE)


def _normalize_ref(text: str) -> str:
    """'ES0182 section 2.10.3', 'es0182 §2.10.3' and 'ES0182  2.10.3' compare equal."""
    return " ".join(_SECTION_WORDS.sub(" ", text).lower().split())


def _references(r: ErrataRecord, bare_section: bool) -> set[str]:
    """Exact names a record can be looked up by."""
    refs = {r.id.lower()}
    if r.vendor_ref:
        refs.add(_normalize_ref(r.vendor_ref))
    if r.source.section:
        for doc in r.source.document_ids():
            refs.add(_normalize_ref(f"{doc} {r.source.section}"))
        if bare_section:
            refs.add(_normalize_ref(r.source.section))
    return refs


def search(
    records: list[ErrataRecord],
    query: str,
    limit: int = 10,
    *,
    bare_section: bool = False,
) -> list[Hit]:
    """Records matching ``query``, best first.

    An exact reference wins outright: the errata id, the vendor's errata number
    ("GPIO-3.14"), or the source document and section ("ES0182 2.10.3", for
    vendors that number errata by section). With ``bare_section`` (the search is
    limited to one chip) the section alone ("2.10.3") also counts.
    """
    q = query.strip().lower()
    if not q:
        return []
    nq = _normalize_ref(q)
    exact = [
        r for r in records if q == r.id.lower() or nq in _references(r, bare_section)
    ]
    if exact:
        return [Hit(r, 1, 1000) for r in exact][:limit]

    words = query_terms(q)
    if not words:
        return []
    required = [
        i
        for i, w in enumerate(words)
        if is_peripheral_word(w) and w not in _PROSE_WORDS
    ]
    hits = []
    for r in records:
        fields = _fields(r)
        per_word = [_word_hits(w, fields, r) for w in words]
        if any(not per_word[i] for i in required):
            continue
        matched = sum(1 for s in per_word if s)
        if matched:
            hits.append(Hit(r, matched, sum(per_word)))
    if hits and len(words) > 1:
        floor = (len(words) + 1) // 2
        if max(h.matched_words for h in hits) >= floor:
            hits = [h for h in hits if h.matched_words >= floor]
    hits.sort(key=lambda h: (-h.matched_words, -h.score, h.record.id))
    return hits[:limit]


def peripheral_only_matches(
    records: list[ErrataRecord], query: str, shown: list[Hit]
) -> tuple[list[str], list[ErrataRecord]]:
    """Errata for the peripherals the query names that the search left out.

    A query such as "uart data lost" keeps only records that match most of its
    words, so a UART erratum whose text says nothing about lost data is dropped.
    It may still be the cause. Returns (peripheral words in the query, records
    whose peripheral or tags match every one of them but are not in ``shown``).
    Prose-like words ("can") do not count as naming a peripheral here.
    """
    words = [
        w for w in query_terms(query) if is_peripheral_word(w) and w not in _PROSE_WORDS
    ]
    if not words:
        return [], []
    groups = [expand_name(w)[0] for w in words]
    shown_ids = {h.record.id for h in shown}
    left_out = [
        r
        for r in records
        if r.id not in shown_ids
        and all(
            compact(r.peripheral) in g or any(compact(t) in g for t in r.tags)
            for g in groups
        )
    ]
    return words, left_out
