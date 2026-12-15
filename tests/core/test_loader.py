import os

import pytest
from mcu_errata_mcp.core import (
    Detectability,
    ErrataDataset,
    UnknownChipError,
    UnknownRevisionError,
    normalize_id_value,
    part_matches,
    patterns_overlap,
)


@pytest.mark.parametrize(
    ("query", "pattern", "expected"),
    [
        ("ACME100AB", "ACME100xx", True),
        ("acme100ab", "ACME100xx", True),
        ("ACME100ABT6", "ACME100xx", True),  # more specific than the pattern
        ("ACME100", "ACME100xx", True),  # leading part of the pattern
        ("ACME10", "ACME100xx", False),  # stops inside the fixed part
        ("ACME200AB", "ACME100xx", False),
        ("", "ACME100xx", False),
    ],
)
def test_part_matches(query, pattern, expected):
    assert part_matches(query, pattern) is expected


def test_patterns_overlap():
    assert patterns_overlap("ACME100xx", "ACME100AB")
    assert not patterns_overlap("ACME100xx", "ACME101xx")


@pytest.mark.parametrize(
    ("a", "b"),
    [("0x1000", "4096"), ("0X1000", 4096), ("3.0", "v3.0"), ("v03.00", "v3.0")],
)
def test_normalize_id_value(a, b):
    assert normalize_id_value(a) == normalize_id_value(b)


def test_chips(dataset: ErrataDataset):
    chips = dataset.chips()
    assert [c.part_numbers for c in chips] == [("ACME100xx", "ACME101xx")]
    assert chips[0].errata_count == 3
    assert dataset.chips(vendor="other") == []


def test_find_chip(dataset):
    chip = dataset.find_chip("ACME101ZZ")
    assert chip.family == "widget"
    with pytest.raises(UnknownChipError) as exc:
        dataset.find_chip("ACME999")
    assert "ACME100xx" in exc.value.known


def test_vague_query_matches_nothing(dataset):
    # "ACME10" stops inside the fixed part of every pattern, so it matches
    # nothing rather than everything.
    assert dataset.find_chips("ACME10") == []


def test_records_for_chip_filters(dataset):
    chip = dataset.find_chip("ACME100AB")
    assert {r.id for r in dataset.records_for_chip(chip)} == {
        "acme-widget-adc-fake-dma-overrun",
        "acme-widget-i2c-fake-stuck-bus",
        "acme-widget-core-fake-rev-a-only",
    }
    rev_c = dataset.records_for_chip(chip, silicon_revision="C")
    assert [r.id for r in rev_c] == ["acme-widget-i2c-fake-stuck-bus"]
    adc = dataset.records_for_chip(chip, peripheral="ADC")
    assert [r.id for r in adc] == ["acme-widget-adc-fake-dma-overrun"]


def test_revision_alias_and_unknown(dataset):
    chip = dataset.find_chip("ACME100AB")
    assert dataset.get_revision(chip, "2").name == "B"
    assert len(dataset.records_for_chip(chip, silicon_revision="2")) == 2
    with pytest.raises(UnknownRevisionError) as exc:
        dataset.records_for_chip(chip, silicon_revision="Z")
    assert exc.value.known == ["A", "B", "C"]


def test_resolve_revision(dataset):
    chip = dataset.find_chip("ACME100AB")
    assert dataset.resolve_revision(chip, "0x2000").name == "B"
    assert dataset.resolve_revision(chip, 0x3000).name == "C"
    assert dataset.resolve_revision(chip, "0x4000") is None


def test_record_views(dataset):
    r = dataset.get_record("ACME-WIDGET-I2C-FAKE-STUCK-BUS")
    assert r is not None
    assert r.detectability is Detectability.DOCUMENTATION_ONLY
    assert not r.is_verified()
    s = r.summary()
    assert s["source"] == "FAKE-ES0001 rev 3 (2025-01-31), section 2.2.1"
    assert s["source_url"].startswith("https://")
    assert s["unverified_fields"] == ["fixed_in_revision"]
    full = r.to_dict()
    assert full["fixed_in_revision"] is None  # meaningful null is kept
    assert "steps" not in full["workaround"]


def test_skipping_the_schema_gives_the_same_dataset():
    from mcu_errata_mcp.core.loader import DATA_DIR_ENV, load_bundled_or, load_dataset

    if os.environ.get(DATA_DIR_ENV):
        pytest.skip("$MCU_ERRATA_MCP_DATA_DIR is set")
    full = load_dataset()
    fast = load_bundled_or()
    assert fast.records == full.records
    assert fast.revision_maps == full.revision_maps


def test_skipping_the_schema_keeps_the_cross_file_rules(data_copy):
    import shutil

    from mcu_errata_mcp.core import DataValidationError
    from mcu_errata_mcp.core.loader import _load

    # A second copy of one data file duplicates every record id in it.
    src = next(data_copy.glob("*/*/*.yaml"))
    shutil.copy(src, src.with_name("copy-" + src.name))
    with pytest.raises(DataValidationError):
        _load(data_copy, check_schema=False)


def test_is_bundled_data(monkeypatch, tmp_path):
    from mcu_errata_mcp.core.loader import (
        DATA_DIR_ENV,
        LEGACY_DATA_DIR_ENV,
        is_bundled_data,
    )

    monkeypatch.delenv(DATA_DIR_ENV, raising=False)
    monkeypatch.delenv(LEGACY_DATA_DIR_ENV, raising=False)
    assert is_bundled_data(None)
    assert not is_bundled_data(tmp_path)
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path))
    assert not is_bundled_data(None)


def test_old_data_dir_variable_still_works(monkeypatch, tmp_path):
    from mcu_errata_mcp.core.loader import (
        DATA_DIR_ENV,
        LEGACY_DATA_DIR_ENV,
        default_data_dir,
    )

    monkeypatch.delenv(DATA_DIR_ENV, raising=False)
    monkeypatch.setenv(LEGACY_DATA_DIR_ENV, str(tmp_path / "old"))
    assert default_data_dir() == tmp_path / "old"
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path / "new"))
    assert default_data_dir() == tmp_path / "new"
