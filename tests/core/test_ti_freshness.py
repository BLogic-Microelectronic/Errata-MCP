"""importers/ti/ti_freshness.py on generated document text (no network, no real PDF)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
_spec = importlib.util.spec_from_file_location(
    "ti_freshness", ROOT / "importers/ti/ti_freshness.py"
)
ti_freshness = importlib.util.module_from_spec(_spec)
sys.modules["ti_freshness"] = ti_freshness
_spec.loader.exec_module(ti_freshness)

pytestmark = pytest.mark.skipif(
    not (DATA / "ti").is_dir(), reason="data/ti not present"
)


def document(doc: str, rev: str, advisories: list[str], older: str = "") -> str:
    """Text shaped like pdftotext output: a footer per page and one heading per advisory."""
    lines = (
        [f"Changes from Revision {older} ({doc}{older}) to Revision {rev}"]
        if older
        else []
    )
    for i, a in enumerate(advisories):
        lines += [f"{a}     Some module", "Details of the advisory.", ""]
        if i % 5 == 0:
            lines.append(
                f"{doc}{rev} - MARCH 2023 - REVISED JULY 2026     Submit Document Feedback"
            )
    return "\n".join(lines) + "\n"


@pytest.fixture(scope="module")
def slaz742():
    return ti_freshness.cited_documents(DATA)["SLAZ742"]


def test_every_ti_document_is_cited_with_one_url():
    docs = ti_freshness.cited_documents(DATA)
    assert len(docs) == 412
    assert all(len(c.urls) == 1 and len(c.revisions) == 1 for c in docs.values())


def test_current_document_has_no_problems(slaz742):
    rev = next(iter(slaz742.revisions))
    text = document("SLAZ742", rev, sorted(slaz742.advisories), older="G")
    assert ti_freshness.compare(slaz742, text) == []


def test_newer_revision_is_reported(slaz742):
    text = document("SLAZ742", "J", sorted(slaz742.advisories))
    problems = ti_freshness.compare(slaz742, text)
    assert problems == ["data cites revision H; the document is now SLAZ742J"]


def test_added_and_removed_advisories_are_listed(slaz742):
    keep = sorted(slaz742.advisories)
    dropped = keep.pop(0)
    rev = next(iter(slaz742.revisions))
    text = document("SLAZ742", rev, keep + ["ADC_ERR_99"])
    problems = ti_freshness.compare(slaz742, text)
    assert problems == [
        "advisories in the document with no record: ADC_ERR_99",
        f"records whose advisory is not in the document: {dropped}",
    ]


def test_text_without_the_literature_number_is_an_error(slaz742):
    with pytest.raises(ValueError, match="never names SLAZ742"):
        ti_freshness.compare(slaz742, "some other document\n")


def test_main_with_offline_text(tmp_path, slaz742, capsys):
    rev = next(iter(slaz742.revisions))
    path = tmp_path / "slaz742.txt"
    path.write_text(
        document("SLAZ742", rev, sorted(slaz742.advisories)), encoding="utf-8"
    )
    assert ti_freshness.main(["--only", "SLAZ742", "--text", f"SLAZ742={path}"]) == 0
    assert "SLAZ742: current" in capsys.readouterr().out


def test_module_names_with_underscores_are_whole_ids():
    assert ti_freshness.ADVISORY_RE.findall("RTC_A_ERR_02 and ADC_ERR_01") == [
        "RTC_A_ERR_02",
        "ADC_ERR_01",
    ]


def test_an_id_wrapped_over_two_lines_is_not_a_new_advisory(slaz742):
    rev = next(iter(slaz742.revisions))
    advisories = sorted(slaz742.advisories)
    text = document("SLAZ742", rev, advisories) + "MATHACL_ERR_0\n1\n"
    assert any(a.startswith("MATHACL_ERR_0") for a in advisories)
    assert ti_freshness.compare(slaz742, text) == []


def test_an_id_the_notes_say_does_not_affect_the_device_is_not_new(slaz742):
    rev = next(iter(slaz742.revisions))
    text = document("SLAZ742", rev, sorted(slaz742.advisories) + ["UART_ERR_98"])
    text = "•   UART_ERR_98 does not affect this device\n" + text
    assert ti_freshness.compare(slaz742, text) == []


def test_a_mention_is_skipped_only_for_the_revision_it_was_checked_on():
    cited = ti_freshness.cited_documents(DATA)["SLAZ741"]
    advisories = sorted(cited.advisories)
    assert "GPIO_ERR_05" not in advisories
    text = document("SLAZ741", "E", advisories) + "see workaround GPIO_ERR_05\n"
    assert ti_freshness.compare(cited, text) == []
    newer = (
        document("SLAZ741", "F", advisories, older="E") + "see workaround GPIO_ERR_05\n"
    )
    assert "advisories in the document with no record: GPIO_ERR_05" in (
        ti_freshness.compare(cited, newer)
    )


def test_msp430_ids_are_read_from_the_advisory_table():
    slaz440 = ti_freshness.cited_documents(DATA)["SLAZ440"]
    rev = next(iter(slaz440.revisions))
    ids = sorted(slaz440.advisories)
    rows = [f"    {a:<22} \u2713       \u2713       \u2713" for a in ids]
    head = [
        "1 Functional Advisories",
        "                          Rev C",
        "                                  Rev B",
        "                                          Rev A",
        "     Errata Number",
    ]
    text = "\n".join(
        [f"SLAZ440{rev} - OCTOBER 2012 - REVISED MAY 2021", *head, *rows, ""]
    )
    assert ti_freshness.compare(slaz440, text) == []
    extra = text.replace(
        rows[0],
        rows[0] + "\n    USCI99                 \u2713       \u2713       \u2713",
    )
    assert ti_freshness.compare(slaz440, extra) == [
        "advisories in the document with no record: USCI99"
    ]
    missing = text.replace(rows[0] + "\n", "")
    assert ti_freshness.compare(slaz440, missing) == [
        f"records whose advisory is not in the document: {ids[0]}"
    ]


def test_two_letter_revisions_are_read_whole():
    text = "\n".join(
        ["SLAZ314AD - OCTOBER 2012 - REVISED MAY 2021"] * 3
        + ["Changes from Revision AC (SLAZ314AC) to Revision AD"]
    )
    assert ti_freshness.document_revision("SLAZ314", text) == "AD"
    assert ti_freshness.document_revision("SLAZ742", "SLAZ742H\nSLAZ742H") == "H"


def test_c2000_titles_stand_in_for_advisory_ids():
    """SPRZ412 advisories have no ids: the titles map gives the matrix rows."""
    cited = ti_freshness.cited_documents(DATA)["SPRZ412"]
    titles = ti_freshness.ti_table.record_titles("SPRZ412")
    assert cited.advisories == set(titles.values())
    head = [
        "SPRZ412N – DECEMBER 2013 – REVISED MAY 2024",
        "                                      Table 1-2. Advisories Matrix",
        "                                                                                 0      A      B      C",
    ]
    rows = [f" {'':<16}{t:<62}{'Yes':^7}" for t in sorted(cited.advisories) if len(t) <= 60]
    long = sorted(t for t in cited.advisories if len(t) > 60)
    for t in long:
        cut = t.rfind(" ", 0, 60)
        rows += [f" {'':<16}{t[:cut]:<62}{'Yes':^7}", f" {'':<16}{t[cut + 1:]}"]
    text = "\n".join(head + rows + ["Submit Document Feedback"]) + "\n"
    assert ti_freshness.compare(cited, text) == []
    dropped = min(cited.advisories)
    text = text.replace(dropped, "ADC: A New Advisory".ljust(len(dropped)))
    problems = ti_freshness.compare(cited, text)
    assert any("ADC: A New Advisory" in p for p in problems), problems
    assert any(dropped in p for p in problems)
