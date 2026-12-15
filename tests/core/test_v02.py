"""Schema v0.2 additions, on small fake data sets written per test."""

import asyncio
import json
import textwrap
from pathlib import Path

import pytest

from mcu_errata_mcp.core import (
    AmbiguousChipError,
    DataValidationError,
    IdEncoding,
    canonical_peripheral,
    load_dataset,
    match_specificity,
    normalize_id_value,
    peripheral_vocabulary,
)
from mcu_errata_mcp.core.schema import SUPPORTED_SCHEMA_VERSIONS, check_schemas
from mcu_errata_mcp.core.server import build_server
from mcu_errata_mcp.core.vocabulary import check_vocabulary
from mcp.server.mcpserver.exceptions import ToolError

SOURCE = """\
source:
  document_id: FAKE-ES0002
  document_revision: "1"
  date: 2025-02-01
  url: https://example.com/fake/FAKE-ES0002
  section: GIZMO-1
"""


def revmap(parts, revisions, *, extra="", family="gizmo"):
    revs = "\n".join(f"  - {{name: {n}, id_value: {v!r}}}" for n, v in revisions)
    return (
        f'schema_version: "0.2"\nkind: revision_map\nvendor: acme\nfamily: {family}\n'
        f"part_numbers: {json.dumps(parts)}\n{extra}"
        "id_source: {location: FAKE_EFUSE, field: REV}\n"
        f"revisions:\n{revs}\n{SOURCE}"
    )


def record(rid, parts, affected, *, peripheral="adc", extra=""):
    body = f"""\
    - id: {rid}
      vendor: acme
      family: gizmo
      part_numbers: {json.dumps(parts)}
      affected_silicon_revisions: {json.dumps(affected)}
      fixed_in_revision: null
      peripheral: {peripheral}
      title: Fake gizmo erratum for tests
      description_summary: Invented erratum used only by the schema v0.2 tests.
      trigger_conditions: [Always, in this fake data]
      workaround: {{status: none}}
      detectability: documentation_only
    """
    src = textwrap.indent(SOURCE, "  ")
    return textwrap.dedent(body) + src + textwrap.indent(textwrap.dedent(extra), "  ")


def write(root: Path, files: dict[str, str]) -> Path:
    """Write files under acme/; a name without a folder goes to acme/gizmo/."""
    for name, text in files.items():
        path = root / "acme" / (name if "/" in name else f"gizmo/{name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return root


def errata_file(*records):
    return 'schema_version: "0.2"\nkind: errata\nrecords:\n' + "".join(records)


def problems(root: Path) -> list[str]:
    with pytest.raises(DataValidationError) as exc:
        load_dataset(root)
    return [f"{p.location} {p.message}" for p in exc.value.problems]


@pytest.fixture
def gizmo(tmp_path):
    """Series-style part names, as in Espressif documents."""
    return load_dataset(
        write(
            tmp_path,
            {
                "rev-gizmo.yaml": revmap(
                    ["GIZMO"],
                    [("v1.0", "v1.0"), ("v3.1", "v3.1")],
                    extra="excluded_part_prefixes: [GIZMO-S2]\nid_encoding: major_minor_mxx\n",
                ),
                "gizmos3/rev-gizmo-s3.yaml": revmap(["GIZMO-S3"], [("v0.1", "v0.1")], family="gizmos3"),
                "errata.yaml": errata_file(
                    record("acme-gizmo-can-fake", ["GIZMO"], ["v3.1"], peripheral="can"),
                ),
            },
        )
    )


# P1.1 ---------------------------------------------------------------------- #


def test_match_specificity():
    assert match_specificity("STM32F407VGT6", "STM32F407xx") == 9
    assert match_specificity("ESP32-S3-WROOM-1", "ESP32-S3") == 8
    assert match_specificity("ESP32-S3-WROOM-1", "ESP32") == 5
    assert match_specificity("NRF52", "ESP32") is None


def test_most_specific_chip_wins(gizmo):
    chip = gizmo.find_chip("GIZMO-S3-MODULE-1")
    assert chip.part_numbers == ("GIZMO-S3",)
    assert [c.part_numbers for c in gizmo.find_chips("GIZMO-S3-MODULE-1")] == [
        ("GIZMO-S3",),
        ("GIZMO",),
    ]
    assert gizmo.find_chip("GIZMO").part_numbers == ("GIZMO",)


def test_tie_is_ambiguous(tmp_path):
    ds = load_dataset(
        write(
            tmp_path,
            {
                "a.yaml": revmap(["GIZMOxA"], [("A", "0x1")]),
                "b.yaml": revmap(["GIZMOxB"], [("A", "0x1")]),
            },
        )
    )
    with pytest.raises(AmbiguousChipError):
        ds.find_chip("GIZMO1")


# P1.2 ---------------------------------------------------------------------- #


def test_excluded_prefix(gizmo):
    assert gizmo.find_chips("GIZMO-S2") == []
    assert gizmo.find_chips("gizmo-s2-mini") == []


def test_excluded_prefix_checks(tmp_path):
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(
                ["GIZMO"], [("A", "0x1")], extra="excluded_part_prefixes: [GIZ, OTHER]\n"
            )
        },
    )
    found = problems(root)
    assert any("would exclude this map's own part numbers" in p for p in found)
    assert any("excludes nothing" in p for p in found)


def test_overlapping_maps_in_one_family_need_exclusion(tmp_path):
    files = {
        "rev-gizmo.yaml": revmap(["GIZMO"], [("A", "0x1")]),
        "rev-gizmo-s2.yaml": revmap(["GIZMO-S2"], [("A", "0x1")]),
    }
    assert any("overlap" in p for p in problems(write(tmp_path, files)))


def test_exclusion_allows_neighbour_map_in_same_family(tmp_path):
    files = {
        "rev-gizmo.yaml": revmap(["GIZMO"], [("A", "0x1")], extra="excluded_part_prefixes: [GIZMO-S2]\n"),
        "rev-gizmo-s2.yaml": revmap(["GIZMO-S2"], [("A", "0x1")]),
    }
    ds = load_dataset(write(tmp_path, files))
    assert ds.find_chip("GIZMO-S2-X").part_numbers == ("GIZMO-S2",)


# P2 ------------------------------------------------------------------------ #


@pytest.mark.parametrize(
    "value, expected",
    [(301, "v3.1"), ("301", "v3.1"), ("v3.1", "v3.1"), (100, "v1.0"), (310, "v3.10"), (3, None), ("99", None)],
)
def test_normalize_mxx(value, expected):
    assert normalize_id_value(value, IdEncoding.MAJOR_MINOR_MXX) == expected


def test_raw_encoding_unchanged():
    assert normalize_id_value(301) == hex(301)
    assert normalize_id_value("0x1000", "raw") == "0x1000"


def test_resolve_mxx(gizmo):
    chip = gizmo.find_chip("GIZMO")
    assert gizmo.resolve_revision(chip, 301).name == "v3.1"
    assert gizmo.resolve_revision(chip, "100").name == "v1.0"
    assert gizmo.resolve_revision(chip, 3) is None


def test_mxx_needs_version_values(tmp_path):
    root = write(
        tmp_path,
        {"rev.yaml": revmap(["GIZMO"], [("A", "0x1")], extra="id_encoding: major_minor_mxx\n")},
    )
    assert any("must be a version" in p for p in problems(root))


def test_tool_rejects_ambiguous_mxx(gizmo):
    server, _ = build_server(gizmo, extensions=[])
    with pytest.raises(ToolError, match="ambiguous"):
        asyncio.run(server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": "3"}))
    out = asyncio.run(server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": "301"}))
    assert out
    # ESP-IDF prints the revision as an integer (esp_chip_info_t.revision); accept it as one.
    as_int = asyncio.run(server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": 301}))
    assert not as_int.is_error
    assert json.loads(as_int.content[0].text)["silicon_revision"] == "v3.1"


# P3 ------------------------------------------------------------------------ #


def test_source_url_may_be_unverified(tmp_path):
    rec = record("acme-gizmo-adc-fake", ["GIZMO"], ["A"], extra="unverified_fields: [source.url]\n")
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [("A", "0x1")]), "e.yaml": errata_file(rec)})
    ds = load_dataset(root)
    assert ds.records[0].unverified_fields == ("source.url",)


def test_archive_url_must_be_https(tmp_path):
    rec = record("acme-gizmo-adc-fake", ["GIZMO"], ["A"])
    rec = rec.replace("section: GIZMO-1", "section: GIZMO-1\n    archive_url: http://example.com/x")
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [("A", "0x1")]), "e.yaml": errata_file(rec)})
    assert any("archive_url" in p for p in problems(root))


# P4 ------------------------------------------------------------------------ #


def test_vocabulary_file_is_valid():
    assert check_schemas() == []
    vocab = peripheral_vocabulary()
    assert {"adc", "can", "usart", "clock", "power", "core"} <= set(vocab.canonical_names)


@pytest.mark.parametrize(
    "name, canon",
    [("twai", "can"), ("UART", "usart"), ("ledc", "pwm"), ("cpu", "core"), ("rcc", "clock"), ("adc", "adc"), ("nope", None)],
)
def test_canonical_peripheral(name, canon):
    assert canonical_peripheral(name) == canon


def test_check_vocabulary_rejects_bad_files():
    assert check_vocabulary({"can": ["uart"], "usart": ["uart"]})
    assert check_vocabulary({"can": ["usart"], "usart": []})
    assert check_vocabulary({"Bad": []})
    assert check_vocabulary([]) != []


def test_record_peripheral_must_be_canonical(tmp_path):
    files = {
        "rev.yaml": revmap(["GIZMO"], [("A", "0x1")]),
        "e.yaml": errata_file(
            record("acme-gizmo-twai-fake", ["GIZMO"], ["A"], peripheral="twai"),
            record("acme-gizmo-zzz-fake", ["GIZMO"], ["A"], peripheral="zzz"),
        ),
    }
    found = problems(write(tmp_path, files))
    assert any("use the canonical name 'can'" in p for p in found)
    assert any("not in schema/peripherals.yaml" in p for p in found)


def test_filter_by_synonym(gizmo):
    chip = gizmo.find_chip("GIZMO")
    assert [r.id for r in gizmo.records_for_chip(chip, peripheral="twai")] == ["acme-gizmo-can-fake"]


# P5, P6, P7 ---------------------------------------------------------------- #


def test_partial_must_be_subset_and_have_note(tmp_path):
    bad_subset = record(
        "acme-gizmo-adc-fake-a",
        ["GIZMO"],
        ["A"],
        extra="partially_affected_revisions: [B]\npartially_affected_note: Some lots only.\n",
    )
    no_note = record("acme-gizmo-adc-fake-b", ["GIZMO"], ["A"], extra="partially_affected_revisions: [A]\n")
    files = {
        "rev.yaml": revmap(["GIZMO"], [("A", "0x1"), ("B", "0x2")]),
        "e.yaml": errata_file(bad_subset),
        "f.yaml": errata_file(no_note),
    }
    found = problems(write(tmp_path, files))
    assert any("must also be in affected_silicon_revisions" in p for p in found)
    assert any("partially_affected_note" in p for p in found)


def test_bad_impact_and_handled_by(tmp_path):
    rec = record("acme-gizmo-adc-fake", ["GIZMO"], ["A"], extra="impact: annoying\n")
    rec = rec.replace("workaround: {status: none}", "workaround: {status: none, handled_by: [{since: v1}]}")
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [("A", "0x1")]), "e.yaml": errata_file(rec)})
    found = problems(root)
    assert any("/impact" in p for p in found)
    assert any("'component' is a required property" in p for p in found)


def test_unverified_needs_value(tmp_path):
    rec = record("acme-gizmo-adc-fake", ["GIZMO"], ["A"], extra="unverified_fields: [impact]\n")
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [("A", "0x1")]), "e.yaml": errata_file(rec)})
    assert any("lists impact but there is no impact" in p for p in problems(root))


def test_v01_files_still_load(dataset):
    assert SUPPORTED_SCHEMA_VERSIONS == ("0.1", "0.2", "0.3", "0.4")
    assert dataset.revision_maps[0].id_encoding is IdEncoding.RAW


def _shared(tmp_path, *, same_errata):
    # Fake revisions B and C share one register value, like ES0182's Y and 4.
    revs = [("A", "0x1"), ("B", "0x2"), ("C", "0x2")]
    records = [record("acme-gizmo-adc-shared-1", ["GIZMO"], ["A", "B", "C"])]
    if not same_errata:
        records.append(record("acme-gizmo-adc-shared-2", ["GIZMO"], ["B"]))
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], revs), "errata.yaml": errata_file(*records)})
    dataset = load_dataset(root)
    return dataset, dataset.find_chip("GIZMO")


def test_shared_value_with_same_errata_is_answered(tmp_path):
    from mcu_errata_mcp.core import SharedRevisionValueError, read_revision, resolve_revision

    dataset, chip = _shared(tmp_path, same_errata=True)
    assert [r.name for r in dataset.revisions_for_id_value(chip, "0x2")] == ["B", "C"]
    with pytest.raises(SharedRevisionValueError) as exc:
        resolve_revision(dataset, chip, "0x2")
    assert exc.value.same_errata and exc.value.candidates == ["B", "C"]
    reading = read_revision(dataset, chip, "0x2")
    assert (reading.revision.name, reading.label) == ("B", "B or C")
    assert "same errata" in reading.note
    server, _ = build_server(dataset, extensions=[])
    out = asyncio.run(server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": "0x2"}))
    data = out[1] if isinstance(out, tuple) else out
    assert "B or C" in json.dumps(data, default=str)


def test_shared_value_with_different_errata_asks_for_the_marking(tmp_path):
    from mcu_errata_mcp.core import AmbiguousRevisionError, read_revision

    dataset, chip = _shared(tmp_path, same_errata=False)
    with pytest.raises(AmbiguousRevisionError, match=r"B: 2, C: 1.*package marking"):
        read_revision(dataset, chip, "0x2")
    server, _ = build_server(dataset, extensions=[])
    with pytest.raises(ToolError, match="revisions B and C the same value"):
        asyncio.run(server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": "0x2"}))
    # The name still works.
    assert read_revision(dataset, chip, "C").label == "C"


def test_record_over_two_maps_names_revisions_of_either(tmp_path):
    """ES0291 style: one erratum for two part groups with different revisions."""
    root = write(
        tmp_path,
        {
            "rev-a.yaml": revmap(["GIZMO-A"], [("A", "0x1000"), ("'1'", "0x1000")]),
            "rev-b.yaml": revmap(["GIZMO-B"], [("B", "0x2000"), ("'1'", "0x2000")]),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-1", ["GIZMO-A", "GIZMO-B"], ["A", "B", "1"]),
            ),
        },
    )
    ds = load_dataset(root)
    assert len(ds.records) == 1


def test_record_over_two_maps_still_needs_a_known_revision(tmp_path):
    root = write(
        tmp_path,
        {
            "rev-a.yaml": revmap(["GIZMO-A"], [("A", "0x1000")]),
            "rev-b.yaml": revmap(["GIZMO-B"], [("B", "0x2000")]),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-1", ["GIZMO-A", "GIZMO-B"], ["A", "Q"]),
            ),
        },
    )
    assert any("revision 'Q' not defined" in p for p in problems(root))
