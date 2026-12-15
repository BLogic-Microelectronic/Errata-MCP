"""importers/sources.py: a fetched PDF must name its own document id and revision."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "sources", ROOT / "importers" / "sources.py"
)
sources = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(sources)


def test_matching_file_passes():
    text = "Mask Set Errata\nMCXN_1P02G\nRev. 3.0 - 27 October 2025"
    assert sources.identity_problem(text, "MCXN_1P02G", "3.0") is None


def test_spacing_and_case_are_ignored():
    assert sources.identity_problem("ES LPC804 Rev 1.3", "ES_LPC804", "1.3") is None


def test_ti_revision_glued_to_the_id():
    assert sources.identity_problem("SLAZ268AB - JUNE 2020", "SLAZ268", "AB") is None


def test_other_document_is_reported():
    why = sources.identity_problem("MCXN_1P02G Rev. 3.0", "MCXNx4x_1P02G", "3.0")
    assert why and "does not name MCXNx4x_1P02G" in why


def test_other_revision_is_reported():
    why = sources.identity_problem("ES0182 Rev 10\n9 01-Jun-2020", "ES0182", "9")
    assert why and "revision 9" in why


def test_revision_prefix_does_not_match_a_longer_number():
    assert sources.identity_problem("ES0182 Rev 10", "ES0182", "1") is not None


def test_revision_does_not_match_a_longer_dotted_number():
    assert sources.identity_problem("ES0182 Rev 9.1", "ES0182", "9") is not None


def test_printed_name_stands_in_for_the_id():
    text = (
        "LPC55S0x/LPC550x\nErrata sheet LPC55S0x/LPC550x\nRev. 1.7 - 19 December 2023"
    )
    assert sources.identity_problem(text, "LPC55S0x_LPC550x_ES", "1.7") is not None
    assert (
        sources.identity_problem(
            text, "LPC55S0x_LPC550x_ES", "1.7", ("LPC55S0x/LPC550x",)
        )
        is None
    )


def test_manifest_printed_names_are_lists():
    assert sources.check() == []


def test_version_and_worded_revisions():
    assert sources.identity_problem("LPC2104/00 Version 2.0", "LPC2104", "2.0") is None
    assert (
        sources.identity_problem("RP2040 Datasheet Release 13", "RP2040", "Release 13")
        is None
    )
    assert sources.identity_problem(
        "RP2040 Datasheet Release 14", "RP2040", "Release 13"
    )
    assert sources.identity_problem("SLAZ268 AB", "SLAZ268", "AB") is None
    assert sources.identity_problem("SLAZ268 LAB", "SLAZ268", "AC")
