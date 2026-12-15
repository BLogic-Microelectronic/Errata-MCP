"""A second source for revision ids (SCHEMA_PROPOSALS.md P22), on fake data
and on the ST maps whose REV_IDs come from a reference manual."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

from .test_v02 import SOURCE, errata_file, problems, record, write

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"

RM_SOURCE = """\
id_value_source:
  document_id: FAKE-RM0001
  document_revision: "2"
  date: 2025-03-01
  url: https://example.com/fake/FAKE-RM0001.pdf
  section: "9.1"
"""


def revmap(version: str, extra: str = RM_SOURCE) -> str:
    return (
        f'schema_version: "{version}"\nkind: revision_map\nvendor: acme\nfamily: gizmo\n'
        'part_numbers: ["GIZMO"]\ndevice_id: "0x123"\n'
        "id_source: {location: FAKE_IDCODE, field: REV}\n"
        "revisions:\n  - {name: A, id_value: '0x1000'}\n  - {name: B, id_value: '0x2000'}\n"
        f"{extra}{SOURCE}"
    )


def test_map_keeps_both_sources(tmp_path):
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap("0.4"),
            "errata.yaml": errata_file(record("acme-gizmo-adc-1", ["GIZMO"], ["A", "B"])),
        },
    )
    data = load_dataset(root)
    chip = data.find_chip("GIZMO")
    m = chip.revision_map
    assert m.source.document_id == "FAKE-ES0002"
    assert m.id_value_source.document_id == "FAKE-RM0001"
    assert m.to_dict()["id_value_source"]["section"] == "9.1"
    assert resolve_revision(data, chip, "0x2000").name == "B"
    view = make_core_tools(data)["list_chips"](vendor="acme")["chips"][0]
    assert view["id_value_source"].startswith("FAKE-RM0001")
    assert view["id_value_source_url"] == "https://example.com/fake/FAKE-RM0001.pdf"


def test_map_without_it_has_none(tmp_path):
    root = write(tmp_path, {"rev.yaml": revmap("0.2", extra="")})
    chip = load_dataset(root).find_chip("GIZMO")
    assert chip.revision_map.id_value_source is None
    assert "id_value_source" not in chip.revision_map.to_dict()


def test_needs_schema_04(tmp_path):
    root = write(tmp_path, {"rev.yaml": revmap("0.2")})
    assert any(p.startswith("/id_value_source ") and "0.4" in p for p in problems(root))


def _sources():
    spec = importlib.util.spec_from_file_location("sources_p22", ROOT / "importers" / "sources.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_manifest_counts_it_as_a_citation(tmp_path):
    root = write(tmp_path, {"rev.yaml": revmap("0.4")})
    cited = _sources().cited_documents(root)
    assert ("acme", "FAKE-RM0001") in cited
    assert ("acme", "FAKE-ES0002") in cited


@pytest.fixture(scope="module")
def real():
    return load_dataset(DATA_DIR)


@pytest.mark.parametrize(
    "part,rm,device_id,revs",
    [
        ("STM32F303K8", "RM0316", "0x438", [("Z", "0x1001")]),
        ("STM32F328C8", "RM0316", "0x438", [("Z", "0x1001")]),
        ("STM32F303VE", "RM0316", "0x446", [("Y", "0x1003")]),
        ("STM32F398VE", "RM0316", "0x446", [("Y", "0x1003")]),
        ("STM32F373CC", "RM0313", "0x432", [("B", "0x2000")]),
        ("STM32F378CC", "RM0313", "0x432", [("B", "0x2000")]),
    ],
)
def test_st_maps_from_reference_manuals(real, part, rm, device_id, revs):
    chip = real.find_chip(part)
    m = chip.revision_map
    assert m.source.document_id.startswith("ES")
    assert m.id_value_source.document_id == rm
    assert m.device_id == device_id
    assert [(r.name, r.id_value) for r in chip.revisions] == revs
    assert not m.unverified_fields
