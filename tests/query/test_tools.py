"""check_before_coding, search_errata and the prompt, through the MCP server."""

import asyncio
import re

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import build_server
from mcu_errata_mcp.core.extensions import discover_extensions
from mcu_errata_mcp.query.prompts import PROMPT_NAME

from .conftest import call

QUERY_TOOLS = ("check_before_coding", "search_errata")


def ids(answer, key="errata"):
    return [e["id"] for e in answer[key]]


# --------------------------------------------------------------------------- #
# Registration
# --------------------------------------------------------------------------- #


def test_tools_registered_read_only_next_to_core(server):
    tools = {t.name: t for t in asyncio.run(server.list_tools())}
    for name in QUERY_TOOLS + ("get_errata", "get_workaround", "list_chips"):
        assert name in tools
    for name in QUERY_TOOLS:
        assert tools[name].annotations.read_only_hint is True
        assert "BEFORE writing" in tools["check_before_coding"].description


def test_entry_point_is_declared_and_loads(qdata):
    assert "query" in [name for name, _ in discover_extensions()]
    _, results = build_server(qdata)
    query = next(r for r in results if r.name == "query")
    assert query.ok and set(QUERY_TOOLS) <= set(query.tools)


def test_prompt_tells_agent_to_check_and_cite(server):
    prompts = {p.name: p for p in asyncio.run(server.list_prompts())}
    assert PROMPT_NAME in prompts
    result = asyncio.run(
        server.get_prompt(PROMPT_NAME, {"chip": "FK32", "peripheral": "uart"})
    )
    text = result.messages[0].content.text
    assert "check_before_coding" in text
    assert "comment" in text and "errata id" in text
    assert 'check_before_coding(chip="FK32", peripheral="uart")' in text
    plain = asyncio.run(server.get_prompt(PROMPT_NAME, {})).messages[0].content.text
    assert "Start now" not in plain


def test_prompt_explains_v02_fields():
    from mcu_errata_mcp.query.prompts import errata_aware_coding

    text = errata_aware_coding()
    for field in (
        "handled_by",
        "partially_affected_at_this_revision",
        "hardware_damage",
    ):
        assert field in text


# --------------------------------------------------------------------------- #
# check_before_coding
# --------------------------------------------------------------------------- #


def test_with_revision_returns_only_errata_for_that_revision(server):
    err, out = call(
        server,
        "check_before_coding",
        chip="FK32",
        peripheral="uart",
        silicon_revision="301",
    )
    assert not err
    assert out["silicon_revision"] == "v3.1"
    assert ids(out) == [
        "fakesp-fk32-usart-fake-fifo-count",
        "fakesp-fk32-core-fake-fifo-read-hang",
    ]
    assert [e["match"] for e in out["errata"]] == ["peripheral", "related"]
    # The v0.0-only erratum is reported as not affecting, with its fix.
    assert out["not_affecting_this_revision"] == [
        {
            "id": "fakesp-fk32-usart-fake-old-silicon",
            "affected_silicon_revisions": ["v0.0"],
            "fixed_in_revision": "v1.0",
        }
    ]
    entry = out["errata"][0]
    for key in (
        "title",
        "trigger_conditions",
        "workaround",
        "source",
        "source_url",
        "detectability",
    ):
        assert entry[key]
    assert entry["workaround"]["steps"]
    assert any("comment" in n for n in out["notes"])
    assert out["sources"][0]["document_revision"] == "2"


def test_without_revision_lists_all_and_says_which_revisions(server):
    err, out = call(server, "check_before_coding", chip="FK32", peripheral="uart")
    assert not err and out["silicon_revision"] is None
    by_id = {e["id"]: e for e in out["errata"]}
    assert by_id["fakesp-fk32-usart-fake-old-silicon"]["affects_all_revisions"] is False
    assert by_id["fakesp-fk32-usart-fake-fifo-count"]["affects_all_revisions"] is True
    # Errata that still affect the newest silicon come before old-silicon-only ones.
    assert ids(out)[-1] == "fakesp-fk32-usart-fake-old-silicon"
    assert any("FAKE_EFUSE" in n for n in out["notes"])


@pytest.mark.parametrize("word", ["can", "CAN", "twai", "TWAI"])
def test_peripheral_synonyms(server, word):
    err, out = call(
        server,
        "check_before_coding",
        chip="fk32",
        peripheral=word,
        silicon_revision="v3.0",
    )
    assert not err and ids(out) == ["fakesp-fk32-can-fake-bus-off"]
    assert out["errata"][0]["unverified_fields"] == ["detectability"]
    assert any("unverified_fields" in n for n in out["notes"])


def test_usart_finds_uart(server):
    _, out = call(
        server,
        "check_before_coding",
        chip="FK32",
        peripheral="usart",
        silicon_revision="v1.0",
    )
    assert "fakesp-fk32-usart-fake-fifo-count" in ids(out)


def test_peripheral_without_errata(server):
    err, out = call(server, "check_before_coding", chip="FK32-S3", peripheral="i2c")
    assert not err and out["count"] == 0 and out["errata"] == []
    note = out["notes"][0]
    assert "No errata for 'i2c'" in note and "Peripherals with errata: adc" in note
    assert out["sources"][0]["document_id"] == "FAKE-DOC-2"


def test_peripheral_errata_only_on_other_revisions(server):
    _, out = call(
        server,
        "check_before_coding",
        chip="FK32-S3",
        peripheral="adc",
        silicon_revision="v0.2",
    )
    assert out["count"] == 0
    assert "affect other revisions" in out["notes"][0]
    assert out["not_affecting_this_revision"][0]["fixed_in_revision"] == "v0.2"


def test_register_style_chip(server):
    _, out = call(
        server,
        "check_before_coding",
        chip="FK407VGT6",
        peripheral="can",
        silicon_revision="0x1001",
    )
    assert out["silicon_revision"] == "Z" and ids(out) == [
        "fakest-fk4-can-fake-mailbox"
    ]
    _, fixed = call(
        server,
        "check_before_coding",
        chip="FK407VGT6",
        peripheral="can",
        silicon_revision="Y",
    )
    assert fixed["count"] == 0


@pytest.mark.parametrize(
    "args,message",
    [
        ({"chip": "NOPE1", "peripheral": "adc"}, "unknown chip"),
        (
            {"chip": "FK32", "peripheral": "adc", "silicon_revision": "v2.0"},
            "known revisions: v0.0, v1.0, v3.0, v3.1",
        ),
        (
            {"chip": "FK32", "peripheral": "adc", "silicon_revision": "3"},
            "ambiguous silicon revision",
        ),
    ],
)
def test_lookup_errors_are_tool_errors_with_choices(server, args, message):
    with pytest.raises(ToolError, match=re.escape(message)):
        asyncio.run(server.call_tool("check_before_coding", args))


def test_module_name_resolves_through_server(server):
    """A module name resolves to its series, not to the shorter FK32 series."""
    _, out = call(server, "check_before_coding", chip="FK32-S3-MOD-1", peripheral="adc")
    assert out["chip"]["family"] == "fk32s3"


def test_other_series_rejected_with_series_list(tools):
    with pytest.raises(ToolError, match="FK32-S2 series"):
        tools["check_before_coding"](chip="FK32-S2", peripheral="uart")


# --------------------------------------------------------------------------- #
# search_errata
# --------------------------------------------------------------------------- #


def test_search_by_words_and_synonyms(server):
    _, out = call(server, "search_errata", query="can bus-off")
    assert ids(out, "results")[0] == "fakesp-fk32-can-fake-bus-off"
    _, out = call(server, "search_errata", query="fifo interrupt")
    assert set(ids(out, "results")[:2]) == {
        "fakesp-fk32-core-fake-fifo-read-hang",
        "fakesp-fk32-usart-fake-fifo-count",
    }


@pytest.mark.parametrize(
    "query", ["UART-9.3", "uart-9.3", "fakesp-fk32-usart-fake-old-silicon"]
)
def test_search_exact_reference(server, query):
    _, out = call(server, "search_errata", query=query)
    assert ids(out, "results") == ["fakesp-fk32-usart-fake-old-silicon"]
    assert out["results"][0]["source_url"].startswith("https://")


def test_search_with_chip_and_limit(server):
    _, out = call(server, "search_errata", query="fake", chip="FK407", limit=5)
    assert sorted(ids(out, "results")) == [
        "fakest-fk4-can-fake-mailbox",
        "fakest-fk4-ethernet-fake-mac-pause",
    ]
    _, out = call(server, "search_errata", query="fake", limit=2)
    assert out["count"] == 2


def test_search_nothing_found(server):
    _, out = call(server, "search_errata", query="zzzz qqqq")
    assert out["count"] == 0 and out["notes"]
    _, out = call(server, "search_errata", query="the of and")
    assert out["count"] == 0


# --------------------------------------------------------------------------- #
# Schema v0.2 fields
# --------------------------------------------------------------------------- #


def test_stated_impact_outranks_detectability(server):
    _, out = call(server, "check_before_coding", chip="FK32-S3", peripheral="lcd")
    ids = [e["id"] for e in out["errata"]]
    # data_corruption (documentation_only) before cosmetic (static)
    assert ids == [
        "fakesp-fk32s3-lcd-fake-frame-mixup",
        "fakesp-fk32s3-lcd-fake-first-pixel-tint",
    ]
    assert [e["impact"] for e in out["errata"]] == ["data_corruption", "cosmetic"]


def test_partially_affected_revision_is_flagged(server):
    _, out = call(
        server,
        "check_before_coding",
        chip="FK32-S3",
        peripheral="lcd",
        silicon_revision="v0.2",
    )
    mixup = next(
        e for e in out["errata"] if e["id"] == "fakesp-fk32s3-lcd-fake-frame-mixup"
    )
    assert mixup["partially_affected_at_this_revision"] is True
    assert "week 10" in mixup["partially_affected_note"]
    assert any("only in some production batches" in n for n in out["notes"])

    _, out = call(
        server,
        "check_before_coding",
        chip="FK32-S3",
        peripheral="lcd",
        silicon_revision="v0.1",
    )
    mixup = next(
        e for e in out["errata"] if e["id"] == "fakesp-fk32s3-lcd-fake-frame-mixup"
    )
    assert "partially_affected_at_this_revision" not in mixup
    assert not any("production batches" in n for n in out["notes"])


def test_handled_by_is_reported(server):
    _, out = call(server, "check_before_coding", chip="FK32-S3", peripheral="lcd")
    mixup = next(
        e for e in out["errata"] if e["id"] == "fakesp-fk32s3-lcd-fake-frame-mixup"
    )
    assert mixup["workaround"]["handled_by"] == [
        {"component": "fake-sdk", "since": "v2.0"}
    ]
    assert any("handled_by" in n for n in out["notes"])


def test_excluded_prefix_is_reported_as_other_series(server):
    # The FK32 map excludes FK32-S2; the resolver names the series instead of
    # answering with FK32 errata or a bare "unknown chip".
    with pytest.raises(ToolError, match="FK32-S2 series"):
        call(server, "check_before_coding", chip="FK32-S2-MOD", peripheral="usart")


def test_family_slug_wider_than_parts_is_not_a_chip(server):
    # "FK4" is the family slug, but the map covers only FK405/FK407: an FK4xx
    # part outside it must not get FK405/407 errata.
    with pytest.raises(ToolError, match="unknown chip"):
        call(server, "check_before_coding", chip="FK4", peripheral="can")
    with pytest.raises(ToolError, match="unknown chip"):
        call(server, "check_before_coding", chip="FK417IG", peripheral="can")


def test_unverified_revision_table_is_reported(server):
    _, out = call(
        server,
        "check_before_coding",
        chip="FK407VG",
        peripheral="can",
        silicon_revision="4",
    )
    assert out["silicon_revision"] == "4"
    assert any("revision map unverified_fields" in n for n in out["notes"])
    assert any(
        n.startswith("Revision 4: Fake. Listed next to 0x1007") for n in out["notes"]
    )


def test_hardware_damage_ranks_above_every_other_impact():
    from types import SimpleNamespace

    from mcu_errata_mcp.core import Impact
    from mcu_errata_mcp.query.ranking import sort_key

    def rec(rid, impact):
        return SimpleNamespace(
            id=rid,
            impact=Impact(impact),
            detectability=SimpleNamespace(
                value="documentation_only" if impact == "hardware_damage" else "static"
            ),
            workaround=SimpleNamespace(status=SimpleNamespace(value="available")),
        )

    records = [
        rec("a", "security"),
        rec("b", "hardware_damage"),
        rec("c", "data_corruption"),
    ]
    assert min(records, key=sort_key).id == "b"


def test_record_for_other_parts_of_the_group_is_left_out(tools):
    # The fake Ethernet erratum lists FK407xx only; FK405 has no MAC.
    out = tools["check_before_coding"](chip="FK405RG", peripheral="ethernet")
    assert out["count"] == 0
    assert any("apply only to FK407xx, not to FK405RG" in n for n in out["notes"])
    out = tools["check_before_coding"](chip="FK407VG", peripheral="ethernet")
    assert [e["id"] for e in out["errata"]] == ["fakest-fk4-ethernet-fake-mac-pause"]
    assert not any("apply only to" in n for n in out["notes"])


def test_search_with_chip_leaves_out_other_parts(tools):
    assert tools["search_errata"](query="pause", chip="FK405RG")["count"] == 0
    assert tools["search_errata"](query="pause", chip="FK407VG")["count"] == 1
    assert tools["search_errata"](query="pause")["count"] == 1


def test_search_peripheral_word_must_match(qdata):
    from mcu_errata_mcp.query.search import search

    records = list(qdata.records)
    assert [h.record.id for h in search(records, "fifo")]  # FIFO alone finds records
    assert search(records, "i2c fifo") == []  # but none of them is about I2C


def test_search_drops_weak_partial_matches(qdata):
    from mcu_errata_mcp.query.search import search

    records = list(qdata.records)
    # "byte" alone would also match the old-silicon UART erratum; it matches one
    # word of three while a better record matches two.
    ids = [h.record.id for h in search(records, "fifo count byte")]
    assert ids == ["fakesp-fk32-usart-fake-fifo-count"]


@pytest.mark.parametrize(
    ("query", "chip"),
    [
        ("FAKE-ES-9 2.5.1", None),
        ("fake-es-9 section 2.5.1", None),
        ("FAKE-ES-9 §2.5.1", None),
        ("2.5.1", "FK407VG"),  # bare section only when the chip is given
    ],
)
def test_search_by_document_section(tools, query, chip):
    out = tools["search_errata"](query=query, chip=chip)
    assert [r["id"] for r in out["results"]] == ["fakest-fk4-can-fake-mailbox"]


def test_bare_section_needs_a_chip(tools):
    out = tools["search_errata"](query="2.5.1")
    assert "fakest-fk4-can-fake-mailbox" not in [r["id"] for r in out["results"]]


def test_revision_as_json_integer_through_the_server():
    """ESP-IDF reports the revision as an integer (301 = v3.1); an agent may send it as one."""
    from mcu_errata_mcp.core import load_dataset

    ds = load_dataset()
    if not any(c.vendor == "espressif" for c in ds.chips()):
        pytest.skip("no Espressif data on this branch")
    srv, _ = build_server(ds)
    is_error, out = call(
        srv,
        "check_before_coding",
        chip="ESP32",
        peripheral="uart",
        silicon_revision=301,
    )
    assert not is_error, out
    assert out["silicon_revision"] == "v3.1"


def test_search_names_peripheral_errata_left_out(tools):
    """A UART erratum that misses the other words is named, not silently dropped."""
    out = tools["search_errata"](query="uart fifo pointers")
    ids = [r["id"] for r in out["results"]]
    assert "fakesp-fk32-usart-fake-old-silicon" not in ids
    note = next(n for n in out["notes"] if "more erratum for 'uart'" in n)
    assert "fakesp-fk32-usart-fake-old-silicon" in note
    assert "check_before_coding" in note


@pytest.mark.parametrize(
    "query",
    ["fifo pointers interrupted", "fakesp-fk32-usart-fake-fifo-count", "uart byte"],
)
def test_search_without_left_out_peripheral_errata_has_no_such_note(tools, query):
    # No peripheral word, an exact reference, or every UART erratum already shown.
    out = tools["search_errata"](query=query)
    assert not any("did not match the other words" in n for n in out.get("notes", []))


@pytest.mark.parametrize(
    "query", ["FAKEDOCID-0009 2.5.1", "fakedocid-0009 section 2.5.1"]
)
def test_search_by_document_alias(tools, query):
    """A record is found by any id its document carries (P17: ES number or DocID)."""
    out = tools["search_errata"](query=query)
    assert [r["id"] for r in out["results"]] == ["fakest-fk4-can-fake-mailbox"]


def test_extensions_in_the_old_group_still_load(monkeypatch):
    from mcu_errata_mcp.core import extensions

    class EP:
        def __init__(self, name):
            self.name = name

        def load(self):
            return self.name

    groups = {
        extensions.EXTENSION_GROUP: [EP("query")],
        extensions.LEGACY_EXTENSION_GROUP: [EP("query"), EP("old_one")],
    }
    monkeypatch.setattr(extensions, "entry_points", lambda group: groups[group])
    assert [name for name, _ in extensions.discover_extensions()] == [
        "query",
        "old_one",
    ]
