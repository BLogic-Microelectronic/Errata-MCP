"""Chip and silicon-revision resolution, including the edge cases."""

import pytest
from mcu_errata_mcp.core import (
    AmbiguousChipError,
    ErrataDataset,
    IdSource,
    RevisionMap,
    SiliconRevision,
    SourceRef,
    UnknownChipError,
    UnknownRevisionError,
)
from mcu_errata_mcp.query import (
    AmbiguousRevisionError,
    ChipNotCoveredError,
    resolve_chip,
    resolve_revision,
)
from mcu_errata_mcp.query.resolve import uses_version_ids

from .conftest import FAKE_SERIES


def chip(qdata, query):
    return resolve_chip(qdata, query, known_series=FAKE_SERIES)


# --------------------------------------------------------------------------- #
# Chips
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "query,family",
    [
        ("FK32", "fk32"),  # series name
        ("fk32", "fk32"),  # case
        ("FK32-S3", "fk32s3"),  # longer series that shares the prefix
        ("fk32s3", "fk32s3"),  # family slug / SDK target name
        ("FK32_S3", "fk32s3"),  # separators ignored for exact names
        ("FK32-S3-MOD-1", "fk32s3"),  # module name: most specific series wins
        ("FK32-S3R8", "fk32s3"),  # variant code after the series
        ("FK32-D0WD", "fk32"),  # variant of the short series
        ("FK407VGT6", "fk4"),  # wildcard pattern, more specific query
        ("FK407", "fk4"),  # leading part of a wildcard pattern
        (" FK405RG ", "fk4"),  # second pattern of the same group, padded
    ],
)
def test_resolves_chip(qdata, query, family):
    assert chip(qdata, query).family == family


@pytest.mark.parametrize(
    "query,series", [("FK32-S2", "FK32-S2"), ("FK32-S31", "FK32-S31")]
)
def test_other_series_with_shared_prefix_is_not_covered(qdata, query, series):
    """'FK32-S2' must not fall back to FK32 errata: it is a different chip."""
    with pytest.raises(ChipNotCoveredError) as exc:
        chip(qdata, query)
    assert exc.value.series == series
    assert "FK32-S3" in str(exc.value)  # lists what is known


@pytest.mark.parametrize("query", ["NOPE123", "", "   ", "FK4"])
def test_unknown_chip_lists_known_parts(qdata, query):
    with pytest.raises(UnknownChipError) as exc:
        chip(qdata, query)
    assert "FK407xx" in str(exc.value)


def test_ambiguous_only_on_a_real_tie():
    src = SourceRef("D", "1", "2025-01-01", "https://example.com/d", "1")
    maps = [
        RevisionMap(
            "v",
            fam,
            ("TIE9xx",),
            IdSource("R", "F"),
            (SiliconRevision("A", "0x1"),),
            src,
        )
        for fam in ("one", "two")
    ]
    ds = ErrataDataset([], maps)
    with pytest.raises(AmbiguousChipError):
        resolve_chip(ds, "TIE9AB", known_series={})


# --------------------------------------------------------------------------- #
# Revisions
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "value,expected",
    [
        ("v3.1", "v3.1"),
        ("V3.1", "v3.1"),
        ("3.1", "v3.1"),  # value as printed without the 'v'
        ("rev v3.0", "v3.0"),  # prefixes agents copy from tool output
        ("revision 1.0", "v1.0"),
        ("301", "v3.1"),  # ESP-IDF MXX form
        (300, "v3.0"),  # integer argument
        ("100", "v1.0"),
    ],
)
def test_version_style_revisions(qdata, value, expected):
    assert resolve_revision(qdata, chip(qdata, "FK32"), value).name == expected


@pytest.mark.parametrize("value", ["3", "0", "1"])
def test_bare_small_number_is_ambiguous(qdata, value):
    with pytest.raises(AmbiguousRevisionError) as exc:
        resolve_revision(qdata, chip(qdata, "FK32"), value)
    assert "v3.1" in str(exc.value) and "MXX" in str(exc.value)


@pytest.mark.parametrize("value", ["v2.0", "200", "v9.9", "banana"])
def test_unknown_revision_lists_valid_names(qdata, value):
    with pytest.raises(UnknownRevisionError) as exc:
        resolve_revision(qdata, chip(qdata, "FK32"), value)
    assert "v0.0, v1.0, v3.0, v3.1" in str(exc.value)


def test_map_id_encoding_reads_integers_as_mxx(qdata):
    # FK32's map says id_encoding: major_minor_mxx, so the core reads any integer
    # form, hex included, as M*100+X: 0x12d == 301 -> v3.1.
    assert resolve_revision(qdata, chip(qdata, "FK32"), "0x12d").name == "v3.1"


@pytest.mark.parametrize(
    "value,expected",
    [
        ("A", "A"),
        ("z", "Z"),
        ("1", "Z"),
        ("0x1001", "Z"),
        ("0X1003", "Y"),
        ("4099", "Y"),
        ("rev Y", "Y"),
    ],
)
def test_register_style_revisions(qdata, value, expected):
    """REV_ID values, letters and aliases (an STM32-like scheme)."""
    assert resolve_revision(qdata, chip(qdata, "FK407VG"), value).name == expected


def test_register_style_small_numbers_are_not_mxx(qdata):
    """MXX conversion applies only to vM.X chips; '2' is just an unknown value here."""
    with pytest.raises(UnknownRevisionError) as exc:
        resolve_revision(qdata, chip(qdata, "FK407"), "2")
    assert not isinstance(exc.value, AmbiguousRevisionError)


def test_uses_version_ids(qdata):
    assert uses_version_ids(chip(qdata, "FK32"))
    assert not uses_version_ids(chip(qdata, "FK407"))


@pytest.mark.parametrize(
    ("query", "expected"),
    [("FK407VGT6", True), ("FK407", True), ("FK405RG", False), ("FK405", False)],
)
def test_record_applies_to_part(qdata, query, expected):
    from mcu_errata_mcp.query.resolve import record_applies_to_part

    record = next(
        r for r in qdata.records if r.id == "fakest-fk4-ethernet-fake-mac-pause"
    )
    assert record_applies_to_part(record, query, chip(qdata, "FK407")) is expected
