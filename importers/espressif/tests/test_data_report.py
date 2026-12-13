"""Tests for the Espressif data report (unverified fields and source links).

The data and the source checkout built here are FAKE: invented records shaped
like data/espressif/, for exercising the report only. Never copy them into data/.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_report as rep

DOCS = "https://docs.espressif.com/projects/esp-chip-errata/en/latest/fk32/"
PAGE = "03-errata-description/fk32/fake-uart.rst"
SHARED = "03-errata-description/shared/fake-shared.rst"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def checkout(tmp_path: Path) -> tuple[Path, str]:
    src = tmp_path / "esp-chip-errata"
    for rel in (PAGE, SHARED, "01-chip-identification/fk32/fake-id.rst"):
        f = src / "docs" / "en" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("Fake\n====\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", str(src))
    _git(src, "add", ".")
    _git(
        src,
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "-q",
        "-m",
        "fake",
    )
    return src, _git(src, "rev-parse", "HEAD")


def _archive(commit: str, rel: str) -> str:
    return f"https://github.com/espressif/esp-chip-errata/blob/{commit}/docs/en/{rel}"


def _record(rid: str, commit: str, rel: str, unverified=(), url=None) -> dict:
    return {
        "id": rid,
        "unverified_fields": list(unverified),
        "source": {
            "url": url or DOCS + rel.replace(".rst", ".html"),
            "archive_url": _archive(commit, rel),
        },
    }


def write_data(root: Path, records: list[dict], map_source: dict, map_unverified=()):
    fam = root / "espressif" / "fk32"
    fam.mkdir(parents=True)
    (fam / "errata-fake.yaml").write_text(
        yaml.safe_dump({"kind": "errata", "records": records}), encoding="utf-8"
    )
    (fam / "revisions-fk32.yaml").write_text(
        yaml.safe_dump(
            {
                "kind": "revision_map",
                "unverified_fields": list(map_unverified),
                "source": map_source,
            }
        ),
        encoding="utf-8",
    )
    return root


@pytest.fixture
def good(tmp_path: Path, checkout) -> tuple[Path, Path, str]:
    src, commit = checkout
    data = write_data(
        tmp_path / "data",
        [
            _record("fake-a", commit, PAGE, unverified=["detectability"]),
            _record("fake-b", commit, PAGE),
            # A shared description is published under the target's own folder.
            _record(
                "fake-c",
                commit,
                SHARED,
                unverified=["detectability", "fixed_in_revision"],
                url=DOCS + "03-errata-description/fk32/fake-shared.html",
            ),
        ],
        {
            "url": DOCS + "01-chip-identification/index.html",
            "archive_url": _archive(commit, "01-chip-identification/fk32/fake-id.rst"),
        },
        map_unverified=["revisions"],
    )
    return data, src, commit


def test_counts_unverified_fields(good):
    data, _, _ = good
    counts, links = rep.read_data(data)
    c = counts["fk32"]
    assert (c.records, c.unverified_records) == (3, 2)
    assert c.fields == {"detectability": 2, "fixed_in_revision": 1}
    assert c.map_fields == ("revisions",)
    assert len(links) == 4


def test_markdown_table(good):
    counts, _ = rep.read_data(good[0])
    table = rep.unverified_table(counts)
    assert (
        "| fk32 | 3 | 2 | detectability (2), fixed_in_revision (1) | revisions |"
        in (table)
    )
    assert "| **all** | 3 | 2 |" in table


def test_good_data_passes_every_offline_check(good, capsys):
    data, src, _ = good
    assert rep.main(["--data-dir", str(data), "--source", str(src)]) == 0
    assert "all passed" in capsys.readouterr().out


def test_static_problems(tmp_path, checkout):
    _, commit = checkout
    other = "0" * 40
    data = write_data(
        tmp_path / "data",
        [
            _record("plain-http", commit, PAGE, url="http://example.com/x.html"),
            _record("other-commit", other, PAGE),
            {"id": "no-source", "source": {}},
        ],
        {"url": DOCS + "index.html", "archive_url": "https://example.com/x.rst"},
    )
    problems = rep.static_problems(rep.read_data(data)[1])
    text = "\n".join(problems)
    assert "plain-http: url is not under" in text
    assert "no-source: no source.url" in text
    assert "no-source: no source.archive_url" in text
    assert "revision map: archive_url is not a pinned esp-chip-errata .rst link" in text
    assert "more than one commit" in text


def test_source_problems(tmp_path, checkout):
    src, commit = checkout
    data = write_data(
        tmp_path / "data",
        [
            _record("missing-file", commit, "03-errata-description/fk32/gone.rst"),
            _record(
                "wrong-page",
                commit,
                PAGE,
                url=DOCS + "03-errata-description/fk32/other.html",
            ),
        ],
        {"url": DOCS + "index.html", "archive_url": _archive(commit, PAGE)},
    )
    problems = rep.source_problems(rep.read_data(data)[1], src)
    text = "\n".join(problems)
    assert (
        "missing-file: docs/en/03-errata-description/fk32/gone.rst does not exist"
        in (text)
    )
    assert "wrong-page: url names docs/en/03-errata-description/fk32/other.rst" in text
    assert len(problems) == 2


def test_commit_missing_from_checkout_is_reported_once(tmp_path, checkout):
    src, _ = checkout
    absent = "1" * 40
    data = write_data(
        tmp_path / "data",
        [_record("a", absent, PAGE), _record("b", absent, PAGE)],
        {"url": DOCS + "index.html", "archive_url": _archive(absent, PAGE)},
    )
    problems = rep.source_problems(rep.read_data(data)[1], src)
    assert len(problems) == 1
    assert "is not in" in problems[0]
    assert rep.main(["--data-dir", str(data), "--source", str(src)]) == 1


def test_online_check_reports_failing_urls(good, monkeypatch):
    data, _, _ = good
    bad = DOCS + PAGE.replace(".rst", ".html")
    monkeypatch.setattr(
        rep, "fetch_status", lambda url, timeout: 404 if url == bad else 200
    )
    problems = rep.online_problems(rep.read_data(data)[1])
    assert problems == [f"{bad}: 404"]  # listed once, though two records cite it


def test_usage_errors(tmp_path):
    assert rep.main(["--data-dir", str(tmp_path)]) == 2
    (tmp_path / "espressif").mkdir()
    assert rep.main(["--data-dir", str(tmp_path), "--source", str(tmp_path)]) == 2


def test_shipped_data_passes_the_static_checks():
    if not (rep.DEFAULT_DATA_DIR / "espressif").is_dir():
        pytest.skip("no Espressif data on this branch")
    counts, links = rep.read_data(rep.DEFAULT_DATA_DIR)
    assert rep.static_problems(links) == []
    assert sum(c.records for c in counts.values()) == len(links) - len(counts)


def test_readme_table_matches_the_data():
    """The README's unverified-fields table is regenerated when the data changes."""
    if not (rep.DEFAULT_DATA_DIR / "espressif").is_dir():
        pytest.skip("no Espressif data on this branch")
    readme = (Path(rep.__file__).parent / "README.md").read_text(encoding="utf-8")
    start = readme.index("<!-- unverified-table:start -->\n") + len(
        "<!-- unverified-table:start -->\n"
    )
    end = readme.index("\n<!-- unverified-table:end -->")
    expected = rep.unverified_table(rep.read_data(rep.DEFAULT_DATA_DIR)[0])
    assert readme[start:end] == expected, (
        "run: uv run python importers/espressif/data_report.py --format markdown"
    )
