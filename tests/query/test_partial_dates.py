"""Month-only and undated source documents (schema v0.4).

Some vendor documents print only a month and year, or no date at all. A
source may then carry ``date: YYYY-MM`` or ``date: null``; nothing fills in a
day or month the document does not print. These tests use invented data under
a temporary directory: the schema, the loader's version check, and what the
core and query tools answer, including that no key is lost from the structured
answers.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from mcu_errata_mcp.core import DataValidationError, build_server, load_dataset
from mcu_errata_mcp.query import register

REVMAP = """\
schema_version: "{version}"
kind: revision_map
vendor: acme
family: gizmo
part_numbers: [GIZMO1]
id_source: {{location: FAKE_EFUSE, field: REV}}
revisions:
  - {{name: A, id_value: "0x1"}}
source:
  document_id: FAKE-DS1
  document_revision: "1"
  date: {map_date}
  url: https://example.com/fake/FAKE-DS1
  section: "1"
"""

RECORDS = """\
  - id: acme-gizmo-adc-month-e1
    vendor: acme
    family: gizmo
    part_numbers: [GIZMO1]
    affected_silicon_revisions: [A]
    fixed_in_revision: null
    peripheral: adc
    title: Fake ADC erratum from a month-dated sheet
    description_summary: Invented erratum used only by the partial-date tests.
    trigger_conditions: [Always, in this fake data]
    workaround: {{status: none}}
    detectability: documentation_only
    source:
      document_id: FAKE-ES1
      document_revision: "G"
      date: {record_date}
      url: https://example.com/fake/FAKE-ES1
      section: "2.1"
"""


def _write(
    root: Path,
    *,
    version: str = "0.4",
    record_date: str = '"2017-03"',
    map_date: str = "null",
    map_version: str | None = None,
) -> Path:
    family = root / "acme" / "gizmo"
    family.mkdir(parents=True, exist_ok=True)
    (family / "revisions.yaml").write_text(
        REVMAP.format(version=map_version or version, map_date=map_date)
    )
    (family / "errata.yaml").write_text(
        f'schema_version: "{version}"\nkind: errata\nrecords:\n'
        + RECORDS.format(record_date=record_date)
    )
    return root


def _problems(root: Path) -> list[str]:
    with pytest.raises(DataValidationError) as exc:
        load_dataset(root)
    return [f"{p.location} {p.message}" for p in exc.value.problems]


def test_month_and_null_dates_load(tmp_path):
    ds = load_dataset(_write(tmp_path))
    r = ds.get_record("acme-gizmo-adc-month-e1")
    assert r.source.date == "2017-03"
    assert r.source.date_precision == "month"
    assert r.source.citation().startswith("FAKE-ES1 rev G (2017-03), section 2.1")
    m = ds.revision_maps[0]
    assert m.source.date is None
    assert m.source.date_precision == "none"
    assert "(undated)" in m.source.citation()


def test_undated_record_keeps_date_key(tmp_path):
    ds = load_dataset(_write(tmp_path, record_date="null"))
    d = ds.get_record("acme-gizmo-adc-month-e1").to_dict()
    assert d["source"]["date"] is None


@pytest.mark.parametrize("version", ["0.2", "0.3"])
def test_partial_dates_need_schema_version_04(tmp_path, version):
    problems = _problems(_write(tmp_path, version=version))
    assert any("/records/0/source/date" in p and "'0.4'" in p for p in problems)
    assert any("/source/date" in p and not p.startswith("/records") for p in problems)


def test_full_dates_still_load_under_older_versions(tmp_path):
    load_dataset(
        _write(
            tmp_path, version="0.2", record_date='"2017-03-15"', map_date='"2017-01-02"'
        )
    )


@pytest.mark.parametrize(
    "bad", ['"2017-13"', '"2017-3"', '"2017"', '"2017-02-30"', '"March 2017"']
)
def test_bad_dates_are_rejected(tmp_path, bad):
    assert _problems(_write(tmp_path, record_date=bad))


@pytest.fixture
def server(tmp_path):
    srv, results = build_server(
        load_dataset(_write(tmp_path)), extensions=[("query", lambda: register)]
    )
    assert results[0].ok, results[0].error
    return srv


def _call(server, name, args):
    result = asyncio.run(server.call_tool(name, args))
    assert not result.is_error, result.content[0].text
    full = json.loads(result.content[0].text)
    assert result.structured_content == full  # no key dropped by the outputSchema
    return full


def test_tools_pass_partial_dates_through(server):
    out = _call(server, "get_errata", {"chip": "GIZMO1"})
    assert out["errata"][0]["id"] == "acme-gizmo-adc-month-e1"

    w = _call(server, "get_workaround", {"errata_id": "acme-gizmo-adc-month-e1"})
    assert w["source"]["date"] == "2017-03"
    assert "(2017-03)" in w["source"]["citation"]

    c = _call(server, "check_before_coding", {"chip": "GIZMO1", "peripheral": "adc"})
    dates = {d["document_id"]: d["date"] for d in c["sources"]}
    assert dates == {"FAKE-ES1": "2017-03", "FAKE-DS1": None}
