"""errata-guard-report: offline link checks and the unverified-field count."""

from __future__ import annotations

from pathlib import Path

import pytest
from errata_guard.core import load_dataset
from errata_guard.core.report import (
    check_links,
    main,
    render_markdown,
    unverified_counts,
    url_problem,
)

ERRATA = Path("acme") / "widget" / "errata-fake-es0001.yaml"
REAL_DATA = Path(__file__).resolve().parents[2] / "data"


def edit(root: Path, old: str, new: str, count: int = 1) -> None:
    path = root / ERRATA
    text = path.read_text(encoding="utf-8")
    assert text.count(old) >= count
    path.write_text(text.replace(old, new, count), encoding="utf-8")


@pytest.mark.parametrize(
    ("url", "problem"),
    [
        ("https://example.com/a.pdf", None),
        ("https://www.st.com/resource/en/errata_sheet/es0182.pdf", None),
        ("http://example.com/a.pdf", "is not https"),
        ("https:///a.pdf", "has no host name"),
        ("https://localhost/a.pdf", "has no host name"),
        ("https://user:pw@example.com/a.pdf", "contains a user name or password"),
        ("https://example.com/a b.pdf", "contains white space"),
    ],
)
def test_url_problem(url, problem):
    assert url_problem(url) == problem


def test_fixture_data_has_no_link_problems(dataset):
    assert check_links(dataset) == []


def test_mixed_document_editions_are_a_problem(data_copy):
    edit(data_copy, 'document_revision: "3"', 'document_revision: "4"')
    problems = check_links(load_dataset(data_copy))
    assert len(problems) == 1
    assert "more than one edition" in problems[0].message
    assert "rev 3 (2025-01-31): 2" in problems[0].message
    assert "rev 4 (2025-01-31): 1" in problems[0].message


def test_one_document_on_several_hosts_is_a_problem(data_copy):
    edit(
        data_copy,
        "url: https://example.com/fake/FAKE-ES0001.pdf",
        "url: https://example.org/fake/FAKE-ES0001.pdf",
    )
    problems = check_links(load_dataset(data_copy))
    assert [p.owner for p in problems] == ["FAKE-ES0001"]
    assert "several hosts" in problems[0].message


def test_bad_url_is_reported_with_its_record(data_copy):
    edit(
        data_copy,
        "url: https://example.com/fake/FAKE-ES0001.pdf",
        "url: https://u:p@example.com/fake/FAKE-ES0001.pdf",
    )
    problems = check_links(load_dataset(data_copy))
    assert any(p.message.endswith("contains a user name or password") for p in problems)


def test_unverified_counts(dataset):
    (group,) = unverified_counts(dataset)
    assert (group.records, group.unverified_records) == (3, 1)
    assert dict(group.fields) == {"fixed_in_revision": 1}
    md = render_markdown("fixtures", [group], [])
    assert "1 of 3 records have fields marked unverified." in md
    assert (
        "| `acme/widget/ACME100xx,ACME101xx` | 3 | 1 | fixed_in_revision (1) | none |"
        in md
    )
    assert "Link checks: OK." in md


def test_main_exit_status(data_copy, capsys):
    assert main([str(data_copy)]) == 0
    edit(data_copy, 'document_revision: "3"', 'document_revision: "4"')
    assert main([str(data_copy), "--format", "markdown"]) == 1
    assert "**Link problems (1):**" in capsys.readouterr().out


@pytest.mark.skipif(not REAL_DATA.is_dir(), reason="shipped data not present")
def test_shipped_data_has_no_link_problems():
    assert check_links(load_dataset(REAL_DATA)) == []
