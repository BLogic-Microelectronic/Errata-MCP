"""importers/sources.py: the source manifest (sources/) against data/, offline."""

from __future__ import annotations

import hashlib
import importlib.util
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
SOURCES = ROOT / "sources"
_spec = importlib.util.spec_from_file_location("sources", ROOT / "importers/sources.py")
sources = importlib.util.module_from_spec(_spec)
sys.modules["sources_manifest"] = sources
_spec.loader.exec_module(sources)

pytestmark = pytest.mark.skipif(not SOURCES.is_dir(), reason="sources/ not present")


def test_manifest_matches_data():
    assert sources.check(DATA, SOURCES) == []


def test_every_vendor_has_a_manifest():
    vendors = {p.name for p in DATA.iterdir() if p.is_dir()}
    assert vendors <= {p.stem for p in SOURCES.glob("*.yaml")}


def test_pdf_sources_are_pdf_links_and_git_sources_pin_a_commit():
    for vendor, entries in sources.load_manifest(SOURCES).items():
        for e in entries:
            assert e["url"].startswith("https://"), e["document_id"]
            if e["kind"] == "git":
                assert len(e["commit"]) == 40, e["document_id"]
            if vendor in ("st", "ti"):
                assert e["kind"] == "pdf", e["document_id"]


def test_document_url_keeps_the_document_root():
    esp = (
        "https://docs.espressif.com/projects/esp-chip-errata/en/latest/esp32c3/"
        "03-errata-description/esp32c3/rmt-x.html"
    )
    assert sources.document_url("espressif", esp).endswith("/esp32c3/index.html")
    nrf = "https://docs.nordicsemi.com/r/bundle/b/page/err/nrf52840/rev3/latest/anomaly_840_1.html"
    assert sources.document_url("nordic", nrf).endswith("/rev3/latest")
    st = "https://www.st.com/resource/en/errata_sheet/es0182-x.pdf"
    assert sources.document_url("st", st) == st


@pytest.fixture
def copy(tmp_path):
    shutil.copytree(SOURCES, tmp_path / "sources")
    return tmp_path / "sources"


def _clear_sha256(sources_dir: Path) -> None:
    """Set every recorded sha256 back to null, so a test starts from a known state."""
    for path in sources_dir.glob("*.yaml"):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"(?m)^  sha256: [0-9a-f]{64}$", "  sha256: null", text)
        text = re.sub(
            r"(?m)^  sha256_checked: '[0-9-]+'$", "  sha256_checked: null", text
        )
        path.write_text(text, encoding="utf-8")


def _edit(path: Path, old: str, new: str, count: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, count), encoding="utf-8")


def test_a_different_revision_is_reported(copy):
    _edit(copy / "st.yaml", "document_revision: '19'", "document_revision: '20'")
    problems = sources.check(DATA, copy)
    assert any("ES0182" in p and "document_revision '19'" in p for p in problems)


def test_a_missing_document_is_reported(copy):
    text = (copy / "ti.yaml").read_text(encoding="utf-8")
    start = text.index("- document_id: SLAZ741")
    end = text.index("- document_id:", start + 1)
    (copy / "ti.yaml").write_text(text[:start] + text[end:], encoding="utf-8")
    assert sources.check(DATA, copy) == [
        "SLAZ741 (ti) is cited in data/ but not in sources/ti.yaml"
    ]


def test_an_uncited_document_is_reported(copy):
    with (copy / "ti.yaml").open("a", encoding="utf-8") as f:
        f.write(
            "- document_id: SLAZ999\n  document_revision: A\n  date: '2026-01-01'\n"
            "  url: https://www.ti.com/lit/pdf/SLAZ999\n  kind: pdf\n"
            "  sha256: null\n  sha256_checked: null\n"
        )
    assert sources.check(DATA, copy) == [
        "sources/ti.yaml SLAZ999: no record or revision map cites it"
    ]


def test_a_bad_sha256_and_a_lone_date_are_reported(copy):
    _clear_sha256(copy)
    _edit(copy / "st.yaml", "  sha256: null\n", "  sha256: ABC\n")
    problems = sources.check(DATA, copy)
    assert any("64 lower-case hex" in p for p in problems)
    assert any("go together" in p for p in problems)


def test_a_wrong_commit_is_reported(copy):
    _edit(copy / "espressif.yaml", "commit: 27c97ff8", "commit: 00000000")
    assert any("records link to commit" in p for p in sources.check(DATA, copy))


def test_set_sha_fills_only_its_own_entry(copy):
    _clear_sha256(copy)
    path = copy / "st.yaml"
    sha = hashlib.sha256(b"%PDF-1.7 test").hexdigest()
    text = sources._set_sha(
        path.read_text(encoding="utf-8"), "ES0206", sha, "2026-12-13"
    )
    path.write_text(text, encoding="utf-8")
    entries = {e["document_id"]: e for e in sources.load_manifest(copy)["st"]}
    assert entries["ES0206"]["sha256"] == sha
    assert entries["ES0206"]["sha256_checked"] == "2026-12-13"
    assert entries["ES0182"]["sha256"] is None
    assert sources.check(DATA, copy) == []


def test_fetch_compares_with_the_recorded_sha(copy, monkeypatch, capsys):
    same = b"%PDF-1.7 same"
    good = hashlib.sha256(same).hexdigest()

    def fake(url, timeout=60.0):
        return same if "es0182" in url else b"%PDF-1.7 " + url.encode()

    monkeypatch.setattr(sources, "fetch_pdf", fake)
    monkeypatch.setattr(sources, "pdf_text", lambda data: None)
    _clear_sha256(copy)
    path = copy / "st.yaml"
    text = sources._set_sha(
        path.read_text(encoding="utf-8"), "ES0182", good, "2026-12-13"
    )
    text = sources._set_sha(text, "ES0206", "0" * 64, "2026-12-13")
    path.write_text(text, encoding="utf-8")
    assert sources.fetch(copy) == 1
    out = capsys.readouterr().out
    assert "ES0182: unchanged" in out
    assert "ES0206: CHANGED" in out
    assert "ES0222: sha256" in out and "not recorded yet" in out


def test_fetch_reports_a_download_that_fails(copy, monkeypatch, capsys):
    def fail(url, timeout=60.0):
        raise OSError("refused")

    monkeypatch.setattr(sources, "fetch_pdf", fail)
    assert sources.fetch(copy) == 2
    assert "could not fetch" in capsys.readouterr().out


def test_fetch_reports_a_file_that_is_not_the_cited_document(copy, monkeypatch, capsys):
    monkeypatch.setattr(sources, "fetch_pdf", lambda url, timeout=60.0: b"%PDF-1.7 x")
    monkeypatch.setattr(sources, "pdf_text", lambda data: "Some other sheet Rev. 1")
    assert sources.fetch(copy, only={"ES0182"}) == 1
    out = capsys.readouterr().out
    assert "ES0182: WRONG FILE?" in out
    assert "ES0206" not in out


def test_fetch_skips_a_sheet_that_needs_an_account(copy, monkeypatch, capsys):
    def fail(url, timeout=60.0):
        raise AssertionError(f"fetched {url}")

    monkeypatch.setattr(sources, "fetch_pdf", fail)
    assert sources.fetch(copy, only={"MCXA156VLL_0P29K"}) == 0
    out = capsys.readouterr().out
    assert "MCXA156VLL_0P29K: not fetched" in out and "needs a vendor account" in out


def test_account_required_is_only_true_on_a_pdf(copy):
    _edit(copy / "nxp.yaml", "account_required: true", "account_required: yes please")
    assert any("account_required" in p for p in sources.check(DATA, copy))


def test_fetch_skips_a_sheet_the_vendor_no_longer_serves(copy, monkeypatch, capsys):
    def fail(url, timeout=60.0):
        raise AssertionError(f"fetched {url}")

    monkeypatch.setattr(sources, "fetch_pdf", fail)
    assert sources.fetch(copy, only={"MCXNx4x_1P02G"}) == 0
    out = capsys.readouterr().out
    assert "MCXNx4x_1P02G: not fetched" in out and "no longer serves" in out


def test_not_available_since_is_a_date(copy):
    _edit(
        copy / "nxp.yaml",
        "not_available_since: '2026-12-15'",
        "not_available_since: last week",
    )
    assert any("not_available_since" in p for p in sources.check(DATA, copy))
