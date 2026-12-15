"""Properties that must hold for every chip, peripheral and revision in the shipped data.

test_real_data.py checks chosen examples. This file walks the whole data set
(every chip group under data/, every part pattern, every peripheral that has
errata, every silicon revision and "revision unknown") and checks what the
query tools promise an agent:

- every record can be reached through check_before_coding with its own
  peripheral, from at least one part of its chip group;
- with a revision, the answer holds only errata that affect it, and the errata
  left out are listed under not_affecting_this_revision, so nothing is lost;
- every answer entry cites a source with document revision, date and an https URL;
- search_errata finds a record by its vendor errata number, or by document and
  section when it has none.

New data files are covered without changing this file.
"""

from __future__ import annotations

import re

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import make_query_tools


@pytest.fixture(scope="module")
def real():
    ds = load_dataset()
    if not ds.records:
        pytest.skip("no data on this branch")
    return ds


@pytest.fixture(scope="module")
def tools(real):
    return make_query_tools(real)


def _cases(ds):
    """(chip query, chip info, peripheral) for every part pattern and peripheral with errata."""
    out = []
    for info in ds.chips():
        for part in info.part_numbers:
            for peripheral in ds.peripherals(info):
                out.append((part, info, peripheral))
    return out


def test_every_record_is_reachable_by_its_peripheral(real, tools):
    reached: set[str] = set()
    for part, _info, peripheral in _cases(real):
        out = tools["check_before_coding"](chip=part, peripheral=peripheral)
        reached.update(e["id"] for e in out["errata"])
    # A record may name fewer parts than its chip group (say, only the 2 MB
    # sizes); ask with its own part patterns as well.
    for rec in real.records:
        if rec.id in reached:
            continue
        for part in rec.part_numbers:
            out = tools["check_before_coding"](chip=part, peripheral=rec.peripheral)
            reached.update(e["id"] for e in out["errata"])
    missing = sorted(r.id for r in real.records if r.id not in reached)
    assert not missing, f"records no check_before_coding call returns: {missing}"


def test_revision_filter_keeps_only_affected_and_loses_nothing(real, tools):
    for part, info, peripheral in _cases(real):
        unknown = tools["check_before_coding"](chip=part, peripheral=peripheral)
        all_ids = {e["id"] for e in unknown["errata"]}
        assert unknown["silicon_revision"] is None
        for rev in info.revisions:
            out = tools["check_before_coding"](
                chip=part, peripheral=peripheral, silicon_revision=rev.name
            )
            assert out["silicon_revision"] == rev.name
            kept = {e["id"] for e in out["errata"]}
            dropped = {e["id"] for e in out.get("not_affecting_this_revision", [])}
            for e in out["errata"]:
                assert rev.name in e["affected_silicon_revisions"], (
                    part,
                    rev.name,
                    e["id"],
                )
            for e in out.get("not_affecting_this_revision", []):
                assert rev.name not in e["affected_silicon_revisions"], (
                    part,
                    rev.name,
                    e["id"],
                )
            assert kept.isdisjoint(dropped)
            assert kept | dropped == all_ids, (part, peripheral, rev.name)
            assert out["count"] == len(out["errata"])
            assert out["notes"], "every answer carries at least one note"


def test_every_entry_cites_a_dated_source(real, tools):
    # A full date, or (schema 0.4) a month-only date or none when the sheet
    # prints no day; the citation then says "undated".
    date = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")
    by_id = {r.id: r for r in real.records}
    for part, _info, peripheral in _cases(real):
        out = tools["check_before_coding"](chip=part, peripheral=peripheral)
        for e in out["errata"]:
            src = by_id[e["id"]].source
            assert e["source_url"].startswith("https://"), e["id"]
            assert src.document_revision, e["id"]
            assert src.document_revision in e["source"], (e["id"], e["source"])
            if src.date is None:
                assert "undated" in e["source"], (e["id"], e["source"])
            else:
                assert date.match(src.date), (e["id"], src.date)
                assert src.date in e["source"], (e["id"], e["source"])
        for s in out["sources"]:
            assert s["document_revision"], s
            assert s["date"] is None or date.match(s["date"]), s


def test_answers_are_deterministic(real, tools):
    for part, _info, peripheral in _cases(real):
        a = tools["check_before_coding"](chip=part, peripheral=peripheral)
        b = tools["check_before_coding"](chip=part, peripheral=peripheral)
        assert a == b


@pytest.mark.parametrize("family", ["esp32", "esp32s3", "esp32c3"])
def test_search_by_vendor_errata_number(real, tools, family):
    records = [r for r in real.records if r.family == family and r.vendor_ref]
    if not records:
        pytest.skip(f"no {family} data on this branch")
    for r in records:
        out = tools["search_errata"](query=r.vendor_ref, chip=r.part_numbers[0])
        ids = [x["id"] for x in out["results"]]
        assert ids and ids[0] == r.id, (r.vendor_ref, ids[:3])


def test_search_by_document_section(real, tools):
    """Records without a vendor errata number (ST) are found by "<document> <section>"."""
    records = [r for r in real.records if not r.vendor_ref and r.source.section]
    if not records:
        pytest.skip("no records located by section on this branch")
    # C2000 errata (SPRZ412) have no advisory ids and cite the chapter, which
    # several records share: those are found together at the top.
    groups: dict[tuple[str, str], list] = {}
    for r in records:
        groups.setdefault((r.source.document_id, r.source.section), []).append(r)
    for (doc, section), group in groups.items():
        query = f"{doc} {section}"
        for r in group:
            out = tools["search_errata"](
                query=query, chip=r.part_numbers[0], limit=len(group) + 5
            )
            ids = [x["id"] for x in out["results"]]
            assert r.id in ids[: len(group)], (query, r.id, ids[:3])
