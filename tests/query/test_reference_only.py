"""Reference-only records (schema v0.3).

A reference-only record keeps facts and a link (vendor_ref, revisions,
peripheral, source) and no text of ours about the erratum, for vendor documents
whose terms do not allow our own summaries. These tests use invented data under
a temporary directory: the schema, the loader checks, and what the core and
query tools answer for such a record, including that no key is lost from the
structured answers.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from mcu_errata_mcp.core import DataValidationError, build_server, load_dataset
from mcu_errata_mcp.core.loader import REFERENCE_ONLY_DESCRIPTION
from mcu_errata_mcp.core.models import Detectability, WorkaroundStatus
from mcu_errata_mcp.query import register

REVMAP = """\
schema_version: "0.2"
kind: revision_map
vendor: acme
family: gizmo
part_numbers: [GIZMO1]
id_source: {location: FAKE_EFUSE, field: REV}
revisions:
  - {name: A, id_value: "0x1"}
  - {name: B, id_value: "0x2"}
source:
  document_id: FAKE-DS1
  document_revision: "1"
  date: "2026-01-01"
  url: https://example.com/fake/FAKE-DS1
  section: "1"
"""

REF_RECORD = """\
  - id: acme-gizmo-usb-ref-e1
    vendor_ref: GIZMO-E1
    reference_only: true
    vendor: acme
    family: gizmo
    part_numbers: [GIZMO1]
    affected_silicon_revisions: [A]
    fixed_in_revision: B
    peripheral: usbd
    source:
      document_id: FAKE-ES1
      document_revision: "2"
      date: "2026-02-02"
      url: https://example.com/fake/FAKE-ES1
      section: Appendix B
"""

FULL_RECORD = """\
  - id: acme-gizmo-adc-full-e2
    vendor: acme
    family: gizmo
    part_numbers: [GIZMO1]
    affected_silicon_revisions: [A, B]
    fixed_in_revision: null
    peripheral: adc
    title: Fake ADC erratum for tests
    description_summary: Invented erratum used only by the reference-only tests.
    trigger_conditions: [Always, in this fake data]
    workaround: {status: none}
    detectability: documentation_only
    source:
      document_id: FAKE-ES2
      document_revision: "1"
      date: "2026-03-03"
      url: https://example.com/fake/FAKE-ES2
      section: "2.1"
"""


def _write(root: Path, records: str, version: str = "0.3") -> Path:
    family = root / "acme" / "gizmo"
    family.mkdir(parents=True, exist_ok=True)
    (family / "revisions.yaml").write_text(REVMAP)
    (family / "errata.yaml").write_text(
        f'schema_version: "{version}"\nkind: errata\nrecords:\n{records}'
    )
    return root


def _problems(root: Path) -> list[str]:
    with pytest.raises(DataValidationError) as exc:
        load_dataset(root)
    return [f"{p.location} {p.message}" for p in exc.value.problems]


@pytest.fixture
def data(tmp_path):
    return _write(tmp_path, REF_RECORD + FULL_RECORD)


def test_reference_record_loads_with_fixed_text(data):
    ds = load_dataset(data)
    r = ds.get_record("acme-gizmo-usb-ref-e1")
    assert r.reference_only
    assert r.vendor_ref == "GIZMO-E1"
    assert r.title == "GIZMO-E1: reference only, read the source document"
    assert r.description_summary == REFERENCE_ONLY_DESCRIPTION
    assert r.trigger_conditions == ()
    assert r.workaround.status is WorkaroundStatus.NOT_SUMMARIZED
    assert r.detectability is Detectability.DOCUMENTATION_ONLY
    assert r.affects("A") and not r.affects("B")
    assert not ds.get_record("acme-gizmo-adc-full-e2").reference_only


def test_to_dict_gives_back_only_the_stored_fields(data):
    d = load_dataset(data).get_record("acme-gizmo-usb-ref-e1").to_dict()
    assert d["reference_only"] is True
    for key in (
        "title",
        "description_summary",
        "trigger_conditions",
        "workaround",
        "detectability",
    ):
        assert key not in d
    assert d["fixed_in_revision"] == "B"


@pytest.mark.parametrize(
    "extra",
    [
        "    title: A title of ours\n",
        "    description_summary: Something about the erratum, in our words.\n",
        "    trigger_conditions: [Something]\n",
        "    workaround: {status: none}\n",
        "    detectability: static\n",
        "    impact: functional\n",
        "    unverified_fields: [workaround]\n",
    ],
)
def test_reference_record_rejects_text_fields(tmp_path, extra):
    root = _write(
        tmp_path, REF_RECORD.replace("    source:\n", extra + "    source:\n")
    )
    assert _problems(root)


def test_reference_record_needs_vendor_ref(tmp_path):
    root = _write(tmp_path, REF_RECORD.replace("    vendor_ref: GIZMO-E1\n", ""))
    assert any("vendor_ref" in p for p in _problems(root))


def test_reference_record_needs_schema_version_03(tmp_path):
    root = _write(tmp_path, REF_RECORD, version="0.2")
    assert any("schema_version '0.3'" in p for p in _problems(root))


def test_full_record_still_needs_its_text_fields(tmp_path):
    root = _write(
        tmp_path, FULL_RECORD.replace("    title: Fake ADC erratum for tests\n", "")
    )
    assert any("title" in p for p in _problems(root))


@pytest.fixture
def server(data):
    srv, results = build_server(
        load_dataset(data), extensions=[("query", lambda: register)]
    )
    assert results[0].ok, results[0].error
    return srv


def _call(server, name, args):
    result = asyncio.run(server.call_tool(name, args))
    assert not result.is_error, result.content[0].text
    full = json.loads(result.content[0].text)
    assert result.structured_content == full  # no key dropped by the outputSchema
    return full


def test_core_tools_mark_reference_records(server):
    out = _call(server, "get_errata", {"chip": "GIZMO1"})
    by_id = {e["id"]: e for e in out["errata"]}
    assert by_id["acme-gizmo-usb-ref-e1"]["reference_only"] is True
    assert by_id["acme-gizmo-usb-ref-e1"]["workaround_status"] == "not_summarized"
    assert "reference_only" not in by_id["acme-gizmo-adc-full-e2"]
    assert any("reference_only" in n for n in out["notes"])

    w = _call(server, "get_workaround", {"errata_id": "acme-gizmo-usb-ref-e1"})
    assert w["reference_only"] is True
    assert w["vendor_ref"] == "GIZMO-E1"
    assert w["trigger_conditions"] == []
    assert w["source"]["url"] == "https://example.com/fake/FAKE-ES1"
    assert any("reference_only" in n for n in w["notes"])


def test_check_before_coding_lists_reference_records(server):
    out = _call(
        server,
        "check_before_coding",
        {"chip": "GIZMO1", "peripheral": "usbd", "silicon_revision": "A"},
    )
    assert [e["id"] for e in out["errata"]] == ["acme-gizmo-usb-ref-e1"]
    entry = out["errata"][0]
    assert entry["reference_only"] is True
    assert entry["workaround"] == {"status": "not_summarized"}
    assert any("reference_only" in n for n in out["notes"])

    fixed = _call(
        server,
        "check_before_coding",
        {"chip": "GIZMO1", "peripheral": "usbd", "silicon_revision": "B"},
    )
    assert fixed["count"] == 0


def test_search_finds_reference_record_by_vendor_ref(server):
    out = _call(server, "search_errata", {"query": "GIZMO-E1"})
    assert out["results"][0]["id"] == "acme-gizmo-usb-ref-e1"
    assert out["results"][0]["reference_only"] is True
    assert any("reference_only" in n for n in out["notes"])
