"""importers/st/st_freshness.py on generated sheet text (no network, no real PDF)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
_spec = importlib.util.spec_from_file_location(
    "st_freshness", ROOT / "importers/st/st_freshness.py"
)
st_freshness = importlib.util.module_from_spec(_spec)
sys.modules["st_freshness"] = st_freshness
_spec.loader.exec_module(st_freshness)

pytestmark = pytest.mark.skipif(
    not (DATA / "st").is_dir(), reason="data/st not present"
)


def sheet(doc: str, rev: str, sections: list[str]) -> str:
    """Text shaped like pdftotext output: a cover line and one heading per erratum."""
    lines = [f"{doc} - Rev {rev} - July 2026", ""]
    majors: list[str] = []
    for s in sections:
        major = ".".join(s.split(".")[:2])
        if major not in majors:
            majors.append(major)
            lines.append(f"{major}   Core")
        lines.append(f"{s}   Generated heading {s}")
    return "\n".join(lines) + "\n"


@pytest.fixture(scope="module")
def es0182():
    return st_freshness.cited_documents(DATA)["ES0182"]


def test_data_cites_one_revision_and_url(es0182):
    assert es0182.revisions == {"19"}
    assert len(es0182.urls) == 1
    assert len(es0182.sections) == 91


def test_same_revision_and_sections_is_current(es0182):
    text = sheet("ES0182", "19", sorted(es0182.sections))
    assert st_freshness.compare(es0182, text) == []


def test_new_revision_and_new_section_are_reported(es0182):
    text = sheet("ES0182", "20", [*sorted(es0182.sections), "2.17.1"])
    problems = st_freshness.compare(es0182, text)
    assert any("the sheet is now Rev 20" in p for p in problems)
    assert any(
        p.endswith("sections in the sheet with no record: 2.17.1") for p in problems
    )


def test_removed_section_is_reported(es0182):
    kept = sorted(es0182.sections - {"2.10.3"})
    problems = st_freshness.compare(es0182, sheet("ES0182", "19", kept))
    assert problems == ["records whose section is not in the sheet: 2.10.3"]


def test_wrong_document_and_missing_cover(es0182):
    assert any(
        "serves ES0999" in p
        for p in st_freshness.compare(es0182, sheet("ES0999", "19", []))
    )
    with pytest.raises(ValueError, match="no cover line"):
        st_freshness.compare(es0182, "no cover here\n")


def test_main_with_local_text(tmp_path, es0182, capsys):
    current = tmp_path / "current.txt"
    current.write_text(sheet("ES0182", "19", sorted(es0182.sections)), encoding="utf-8")
    assert st_freshness.main(["--only", "ES0182", "--text", f"ES0182={current}"]) == 0
    assert "ES0182: current" in capsys.readouterr().out

    newer = tmp_path / "newer.txt"
    newer.write_text(sheet("ES0182", "20", sorted(es0182.sections)), encoding="utf-8")
    assert st_freshness.main(["--only", "ES0182", "--text", f"ES0182={newer}"]) == 1

    assert (
        st_freshness.main(
            ["--only", "ES0182", "--text", f"ES0182={tmp_path / 'missing.txt'}"]
        )
        == 2
    )


def test_three_digit_document_number_is_read():
    es096 = st_freshness.cited_documents(DATA)["ES096"]
    rev = next(iter(es096.revisions))
    text = sheet("ES096", rev, sorted(es096.sections, key=st_freshness._section_key))
    assert st_freshness.compare(es096, text) == []


def test_new_limitations_are_read_from_table_3(es0182):
    """Documentation errata (Table 4) and repeated headings are not new limitations."""
    sections = sorted(es0182.sections)
    rows = [f"   Core   {s}    Generated limitation {s}       A      A" for s in sections]
    table = [
        "Table 3. Summary of device limitations",
        *rows,
        "Table 4. Summary of device documentation errata",
        "   TIM   2.40.1   A documentation erratum",
    ]
    text = sheet("ES0182", "19", sections + ["2.40.1"]).replace("\n\n", "\n\n" + "\n".join(table) + "\n\n", 1)
    assert st_freshness.compare(es0182, text) == []

    table.insert(1 + len(rows), "   Core   2.40.2   A new limitation          N      N")
    text = sheet("ES0182", "19", sections + ["2.40.1", "2.40.2"]).replace(
        "\n\n", "\n\n" + "\n".join(table) + "\n\n", 1
    )
    assert st_freshness.compare(es0182, text) == ["sections in the sheet with no record: 2.40.2"]
