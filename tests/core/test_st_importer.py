"""importers/st/es_index.py on fake errata-sheet text (not a real document)."""

import importlib.util
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("es_index", ROOT / "importers/st/es_index.py")
es_index = importlib.util.module_from_spec(_spec)
sys.modules["es_index"] = es_index  # dataclasses look the module up
_spec.loader.exec_module(es_index)

FAKE = """\
FAKE errata sheet for tests
ES9999 - Rev 4 - March 2025

Contents
2.1.1   Fake core stall ........................................ 7
2.1     Core
2.1.1   Fake core stall on fake instruction
2.13    bxCAN
2.13.1  Fake mailbox lost
2.13.1  Fake mailbox lost
2.20    Widgetron
2.20.1  Unknown block issue

Revision history
Date          Revision   Changes
02-Jan-2024   3          Fake change.
14-Mar-2025   4          Fake erratum added.
"""


def test_index_finds_revision_date_and_headings():
    idx = es_index.index_text(FAKE)
    assert (idx.document_id, idx.document_revision, idx.date) == ("ES9999", "4", "2025-03-14")
    assert [(e.section, e.peripheral) for e in idx.errata] == [
        ("2.1.1", "core"),
        ("2.13.1", "can"),
        ("2.20.1", None),
    ]
    assert any("Widgetron" in w for w in idx.warnings)


def test_missing_cover_and_history_warn():
    idx = es_index.index_text("2.1 Core\n2.1.1 Something\n")
    assert idx.document_id is None and idx.date is None
    assert any("cover line" in w for w in idx.warnings)


def test_skeleton_is_yaml_but_not_valid_data():
    idx = es_index.index_text(FAKE)
    text = es_index.skeleton(idx, vendor="st", family="stm32f4", url="https://example.com/x.pdf")
    doc = yaml.safe_load(text)
    assert doc["records"][1]["source"]["section"] == "2.13.1"
    assert doc["records"][1]["peripheral"] == "can"
    from mcu_errata_mcp.core import validate_document

    assert validate_document(doc, Path("draft.yaml"))  # TODO fields must fail


def test_peripheral_names_are_canonical():
    from mcu_errata_mcp.core import peripheral_vocabulary

    vocab = peripheral_vocabulary()
    assert all(vocab.is_canonical(v) for v in es_index.PERIPHERAL_NAMES.values())
