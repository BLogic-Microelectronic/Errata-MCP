"""mcu-errata-mcp-report: offline link checks and the unverified-field count."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.report import (
    check_links,
    host_problem,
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
    several = [p for p in problems if "several hosts" in p.message]
    assert [p.owner for p in several] == ["FAKE-ES0001"]
    # example.org is not a host of the fake vendor either.
    assert any("is not on a acme source host" in p.message for p in problems)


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


@pytest.mark.parametrize(
    ("vendor", "name", "url", "ok"),
    [
        ("st", "url", "https://www.st.com/resource/en/errata_sheet/es0182.pdf", True),
        ("st", "url", "https://st.com.example.net/es0182.pdf", False),
        ("st", "url", "https://www.ti.com/lit/pdf/SLAZ742", False),
        (
            "raspberrypi",
            "url",
            "https://pip.raspberrypi.com/documents/RP-008371-DS",
            True,
        ),
        (
            "raspberrypi",
            "url",
            "https://datasheets.raspberrypi.com.example.net/rp2040.pdf",
            False,
        ),
        ("ti", "url", "https://www.ti.com/lit/pdf/SLAZ742", True),
        (
            "nordic",
            "url",
            "https://docs.nordicsemi.com/bundle/errata_nRF52840_Rev3/page/ERR/nRF52840/Rev3/latest/err_840.html",
            True,
        ),
        (
            "espressif",
            "url",
            "https://docs.espressif.com/projects/esp-chip-errata/en/latest/esp32/index.html",
            True,
        ),
        (
            "espressif",
            "url",
            "https://docs.espressif.com/projects/esp-idf/en/latest/",
            False,
        ),
        (
            "espressif",
            "archive_url",
            "https://github.com/espressif/esp-chip-errata/blob/abc/x.rst",
            True,
        ),
        (
            "espressif",
            "archive_url",
            "https://github.com/someone/esp-chip-errata/blob/abc/x.rst",
            False,
        ),
        ("st", "archive_url", "https://www.st.com/x.pdf", False),
        ("unknown", "url", "https://example.com/a.pdf", False),
    ],
)
def test_host_problem(vendor, name, url, ok):
    assert (host_problem(vendor, name, url) is None) == ok


def test_link_off_the_vendor_host_is_a_problem(data_copy):
    edit(data_copy, "https://example.com/", "https://example.org/")
    problems = check_links(load_dataset(data_copy))
    assert any("is not on a acme source host" in p.message for p in problems)


class _Answer:
    def __init__(self, status: int):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _fake_urlopen(statuses: dict[str, int]):
    import urllib.error

    def urlopen(req, timeout=None):
        status = statuses[req.full_url]
        if status >= 400:
            raise urllib.error.HTTPError(req.full_url, status, "x", {}, None)
        return _Answer(status)

    return urlopen


def test_check_online_keeps_refusals_apart(monkeypatch):
    import urllib.request

    from mcu_errata_mcp.core.report import check_online

    statuses = {
        "https://a.example/ok": 200,
        "https://a.example/moved": 301,
        "https://a.example/gone": 404,
        "https://b.example/bot": 403,
        "https://b.example/slow": 429,
    }
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(statuses))
    refused: list[str] = []
    problems = check_online(statuses, refused=refused)
    assert [p.owner for p in problems] == ["https://a.example/gone"]
    assert refused == [
        "https://b.example/bot (HTTP 403)",
        "https://b.example/slow (HTTP 429)",
    ]

    # Without a list to collect them, refusals are problems as before.
    assert len(check_online(statuses)) == 3


def test_editions_with_and_without_a_date_are_listed(dataset):
    """A document cited once with a date and once without (schema 0.4) is
    reported, not a crash while sorting the editions."""
    from collections import Counter
    from dataclasses import replace

    from mcu_errata_mcp.core.loader import ErrataDataset

    counts = Counter(r.source.document_id for r in dataset.records)
    doc = next(d for d, n in counts.items() if n > 1)
    records = list(dataset.records)
    i = next(k for k, r in enumerate(records) if r.source.document_id == doc)
    records[i] = replace(records[i], source=replace(records[i].source, date=None))
    problems = check_links(ErrataDataset(records, dataset.revision_maps))
    assert len(problems) == 1
    assert "more than one edition" in problems[0].message
    assert "(None): 1" in problems[0].message


def test_not_available_urls_come_from_the_manifest():
    from mcu_errata_mcp.core.report import not_available_urls

    repo = Path(__file__).resolve().parents[2]
    gone = not_available_urls(repo / "data")
    assert gone == {
        "https://www.nxp.com/docs/en/errata/MCXNx4x_1P02G.pdf": "2026-12-15"
    }
    assert not_available_urls(repo / "tests" / "fixtures" / "data") == {}
