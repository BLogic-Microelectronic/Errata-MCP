from pathlib import Path

import pytest
import yaml

from mcu_errata_mcp.core import DataValidationError, load_dataset, validate_document
from mcu_errata_mcp.core.schema import load_schema

ERRATA_FILE = "acme/widget/errata-fake-es0001.yaml"
REVMAP_FILE = "acme/widget/revisions-acme100.yaml"


def _edit(path: Path, change) -> None:
    doc = yaml.safe_load(path.read_text())
    change(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _problems(data_dir: Path) -> list[str]:
    with pytest.raises(DataValidationError) as exc:
        load_dataset(data_dir)
    return [f"{p.location} {p.message}" for p in exc.value.problems]


def test_schemas_have_ids_and_versions():
    for name in ("common", "errata", "revision_map"):
        schema = load_schema(name)
        assert "/schema/v0.4/" in schema["$id"]


def test_record_requires_spec_fields():
    record = load_schema("errata")["$defs"]["record"]
    # Reference-only records (v0.3) leave out the text fields; every other
    # record needs them (the "else" branch).
    required = set(record["required"]) | set(record["else"]["required"])
    assert required >= {
        "id", "vendor", "family", "part_numbers", "affected_silicon_revisions",
        "fixed_in_revision", "peripheral", "title", "description_summary",
        "trigger_conditions", "workaround", "detectability", "source",
    }


def test_fixtures_are_valid(dataset):
    assert len(dataset.records) == 3
    assert len(dataset.revision_maps) == 1


def test_unknown_kind_rejected():
    problems = validate_document({"kind": "other"}, Path("x.yaml"))
    assert problems and problems[0].location == "/kind"


def test_missing_source_field(data_copy):
    _edit(data_copy / ERRATA_FILE, lambda d: d["records"][0]["source"].pop("section"))
    assert any("'section' is a required property" in p for p in _problems(data_copy))


def test_bad_detectability(data_copy):
    def change(d):
        d["records"][0]["detectability"] = "maybe"
    _edit(data_copy / ERRATA_FILE, change)
    assert any("/records/0/detectability" in p for p in _problems(data_copy))


def test_bad_date(data_copy):
    def change(d):
        d["records"][0]["source"]["date"] = "2025-13-45"
    _edit(data_copy / ERRATA_FILE, change)
    assert any("/source/date" in p for p in _problems(data_copy))


def test_workaround_needs_summary_unless_none(data_copy):
    _edit(data_copy / ERRATA_FILE, lambda d: d["records"][0]["workaround"].pop("summary"))
    assert any("'summary' is a required property" in p for p in _problems(data_copy))


def test_unknown_field_rejected(data_copy):
    def change(d):
        d["records"][0]["severity"] = "high"
    _edit(data_copy / ERRATA_FILE, change)
    assert any("Additional properties" in p for p in _problems(data_copy))


def test_undefined_revision(data_copy):
    def change(d):
        d["records"][0]["affected_silicon_revisions"] = ["A", "Q"]
    _edit(data_copy / ERRATA_FILE, change)
    assert any("revision 'Q' not defined" in p for p in _problems(data_copy))


def test_alias_must_not_be_used_in_records(data_copy):
    def change(d):
        d["records"][0]["affected_silicon_revisions"] = ["A", "2"]
    _edit(data_copy / ERRATA_FILE, change)
    assert any("use 'B'" in p for p in _problems(data_copy))


def test_fixed_revision_not_also_affected(data_copy):
    def change(d):
        d["records"][0]["fixed_in_revision"] = "A"
    _edit(data_copy / ERRATA_FILE, change)
    assert any("also listed as affected" in p for p in _problems(data_copy))


def test_duplicate_id(data_copy):
    def change(d):
        d["records"][1]["id"] = d["records"][0]["id"]
    _edit(data_copy / ERRATA_FILE, change)
    assert any("duplicate id" in p for p in _problems(data_copy))


def test_id_prefix_must_match_vendor_family(data_copy):
    def change(d):
        d["records"][0]["id"] = "other-widget-adc-thing"
    _edit(data_copy / ERRATA_FILE, change)
    assert any("must start with 'acme-widget-'" in p for p in _problems(data_copy))


def test_directory_must_match_vendor(data_copy):
    (data_copy / "acme" / "widget").rename(data_copy / "acme" / "gadget")
    problems = _problems(data_copy)
    assert any("but file is under 'gadget'" in p for p in problems)


def test_record_needs_revision_map(data_copy):
    (data_copy / REVMAP_FILE).unlink()
    assert any("no revision map covers" in p for p in _problems(data_copy))


def test_null_id_value_must_be_marked_unverified(data_copy):
    def change(d):
        d["revisions"][0]["id_value"] = None
    _edit(data_copy / REVMAP_FILE, change)
    assert any("list 'revisions' as unverified" in p for p in _problems(data_copy))


def test_shared_register_value_is_allowed(data_copy):
    # ES0182 Table 2 gives revisions Y and 4 the same REV_ID; the data must be
    # able to say so.
    def change(d):
        d["revisions"][1]["id_value"] = "4096"  # same as 0x1000
    _edit(data_copy / REVMAP_FILE, change)
    chip = load_dataset(data_copy).find_chip("ACME100AB")
    assert [r.name for r in chip.revisions if r.id_value == "4096"] == ["B"]


def test_duplicate_version_value(data_copy):
    def change(d):
        d["id_encoding"] = "major_minor_mxx"
        for i, rev in enumerate(d["revisions"]):
            rev["id_value"] = f"v{i}.0"
        d["revisions"][1]["id_value"] = "v0.0"
    _edit(data_copy / REVMAP_FILE, change)
    assert any("same value as revision 'A'" in p for p in _problems(data_copy))


def test_all_problems_reported_together(data_copy):
    def change(d):
        d["records"][0]["detectability"] = "maybe"
        d["records"][1]["source"]["url"] = "http://insecure.example.com"
    _edit(data_copy / ERRATA_FILE, change)
    assert len(_problems(data_copy)) >= 2
