"""source.document_aliases (SCHEMA_PROPOSALS.md P17), on fake data."""

from __future__ import annotations

from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.models import SourceRef

from .test_v02 import errata_file, problems, record, revmap, write

ALIAS = """\
    document_aliases: [FAKEDOCID-0002]
"""


def with_alias(rec: str, aliases: str = ALIAS) -> str:
    return rec.replace(
        "    document_id: FAKE-ES0002\n", "    document_id: FAKE-ES0002\n" + aliases
    )


def files(rec: str) -> dict[str, str]:
    return {
        "rev.yaml": revmap(["GIZMO"], [("A", "0x1")]),
        "errata.yaml": errata_file(rec),
    }


def test_aliases_load_and_show(tmp_path):
    ds = load_dataset(
        write(tmp_path, files(with_alias(record("acme-gizmo-adc-1", ["GIZMO"], ["A"]))))
    )
    src = ds.get_record("acme-gizmo-adc-1").source
    assert src.document_aliases == ("FAKEDOCID-0002",)
    assert src.document_ids() == ("FAKE-ES0002", "FAKEDOCID-0002")
    assert src.to_dict()["document_aliases"] == ["FAKEDOCID-0002"]


def test_no_aliases_leave_no_key():
    src = SourceRef("D", "1", "2025-01-01", "https://example.com/d", "1")
    assert src.document_ids() == ("D",)
    assert "document_aliases" not in src.to_dict()


def test_bad_alias_is_rejected(tmp_path):
    bad = with_alias(
        record("acme-gizmo-adc-1", ["GIZMO"], ["A"]), "    document_aliases: []\n"
    )
    assert any("document_aliases" in p for p in problems(write(tmp_path, files(bad))))
