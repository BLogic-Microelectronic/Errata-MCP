import asyncio
import json

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcu_errata_mcp.core import CORE_TOOL_NAMES, build_server
from mcu_errata_mcp.core.tools import HANDLED_BY_NOTE, PARTIAL_NOTE


@pytest.fixture(scope="module")
def server(dataset):
    srv, _ = build_server(dataset, extensions=[])
    return srv


def call(server, name, **args):
    result = asyncio.run(server.call_tool(name, args))
    assert not result.is_error
    return json.loads(result.content[0].text)


def test_core_tools_listed_read_only(server):
    tools = {t.name: t for t in asyncio.run(server.list_tools())}
    assert set(CORE_TOOL_NAMES) <= set(tools)
    for name in CORE_TOOL_NAMES:
        assert tools[name].annotations.read_only_hint is True
        assert tools[name].description


def test_list_chips_short_without_filter(server):
    out = call(server, "list_chips")
    assert out["count"] == 1
    assert out["chips"][0] == {
        "vendor": "acme",
        "family": out["chips"][0]["family"],
        "part_numbers": ["ACME100xx", "ACME101xx"],
        "errata_count": out["chips"][0]["errata_count"],
    }
    assert "vendor or family" in out["notes"][0]


def test_list_chips_family_filter(server):
    family = call(server, "list_chips")["chips"][0]["family"]
    out = call(server, "list_chips", family=family.upper())
    assert out["count"] == 1 and "revisions" in out["chips"][0]
    assert call(server, "list_chips", family="nothing")["count"] == 0


def test_list_chips(server):
    out = call(server, "list_chips", vendor="acme")
    assert out["count"] == 1
    chip = out["chips"][0]
    assert chip["part_numbers"] == ["ACME100xx", "ACME101xx"]
    assert chip["revision_id"] == "FAKE_IDCODE.REV"
    assert [r["name"] for r in chip["revisions"]] == ["A", "B", "C"]
    assert chip["source_url"].startswith("https://")
    assert call(server, "list_chips", vendor="nobody")["count"] == 0


def test_get_errata_all_revisions(server):
    out = call(server, "get_errata", chip="ACME100AB")
    # The third fixture erratum is listed for ACME101xx only (P12).
    assert out["count"] == 2
    assert out["silicon_revision"] is None
    assert any("No silicon revision given" in n for n in out["notes"])
    assert any("FAKE_IDCODE.REV" in n for n in out["notes"])
    for e in out["errata"]:
        assert e["source_url"].startswith("https://")
        assert "section" in e["source"]


def test_get_errata_by_revision_name_alias_and_value(server):
    by_name = call(server, "get_errata", chip="ACME100AB", silicon_revision="B")
    by_alias = call(server, "get_errata", chip="ACME100AB", silicon_revision="2")
    by_value = call(server, "get_errata", chip="ACME100AB", silicon_revision="0x2000")
    assert by_name["count"] == by_alias["count"] == by_value["count"] == 2
    assert by_value["silicon_revision"] == "B"


def test_get_errata_peripheral(server):
    out = call(server, "get_errata", chip="ACME100", peripheral="ADC")
    assert [e["id"] for e in out["errata"]] == ["acme-widget-adc-fake-dma-overrun"]
    assert out["errata"][0]["workaround"].startswith("Stop the fake ADC")
    empty = call(server, "get_errata", chip="ACME100", peripheral="can")
    assert empty["count"] == 0
    assert any("adc, core, i2c" in n for n in empty["notes"])


def test_get_errata_unverified_note(server):
    out = call(server, "get_errata", chip="ACME100", peripheral="i2c")
    assert out["errata"][0]["unverified_fields"] == ["fixed_in_revision"]
    assert any("unverified_fields" in n for n in out["notes"])


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ({"chip": "NOPE"}, "known part numbers: ACME100xx"),
        ({"chip": "ACME100", "silicon_revision": "Z"}, "known revisions: A, B, C"),
        ({"chip": "ACME100", "silicon_revision": "0x9999"}, "known revisions"),
    ],
)
def test_get_errata_errors_list_choices(server, args, message):
    with pytest.raises(ToolError, match=message):
        asyncio.run(server.call_tool("get_errata", args))


def test_get_workaround(server):
    out = call(server, "get_workaround", errata_id="acme-widget-adc-fake-dma-overrun")
    assert out["workaround"]["status"] == "available"
    assert len(out["workaround"]["steps"]) == 3
    assert out["trigger_conditions"]
    assert out["source"]["section"] == "2.1.1"
    assert out["source"]["document_revision"] == "3"
    assert out["source"]["date"] == "2025-01-31"
    assert out["source"]["archive_url"].startswith("https://")
    assert out["impact"] == "data_corruption"
    assert out["workaround"]["handled_by"][0]["component"] == "fake-hal"
    assert out["notes"] == [HANDLED_BY_NOTE]
    assert "unverified_fields" not in out


def test_get_workaround_unknown_id(server):
    with pytest.raises(ToolError, match="unknown errata id"):
        asyncio.run(server.call_tool("get_workaround", {"errata_id": "nope"}))


def test_get_errata_peripheral_synonym(server):
    a = call(server, "get_errata", chip="ACME100", peripheral="i2c")
    out = call(server, "get_errata", chip="ACME100", peripheral="CPU")
    assert out["peripheral"] == "core"
    assert a["count"] == 1


def test_partial_revisions_shown(server):
    out = call(server, "get_errata", chip="ACME100", silicon_revision="C")
    entry = next(e for e in out["errata"] if e["id"] == "acme-widget-i2c-fake-stuck-bus")
    assert entry["partially_affected_revisions"] == ["C"]
    assert PARTIAL_NOTE in out["notes"]
    w = call(server, "get_workaround", errata_id="acme-widget-i2c-fake-stuck-bus")
    assert w["partially_affected_note"]
    assert PARTIAL_NOTE in w["notes"]


def test_get_errata_leaves_out_errata_for_other_parts_of_the_group(server):
    out_100 = call(server, "get_errata", chip="ACME100AB")
    out_101 = call(server, "get_errata", chip="ACME101AB")
    assert {e["id"] for e in out_100["errata"]} == {
        "acme-widget-adc-fake-dma-overrun",
        "acme-widget-i2c-fake-stuck-bus",
    }
    assert {e["id"] for e in out_101["errata"]} == {
        "acme-widget-adc-fake-dma-overrun",
        "acme-widget-core-fake-rev-a-only",
    }
    note = next(n for n in out_100["notes"] if "left out" in n)
    assert "1 erratum in this chip group applies" in note and "ACME101xx" in note and "ACME100AB" in note


def test_get_errata_left_out_records_are_not_reported_as_no_errata(server):
    out = call(server, "get_errata", chip="ACME100AB", peripheral="core")
    assert out["count"] == 0
    assert any("left out" in n for n in out["notes"])
    assert not any("No errata for this peripheral" in n for n in out["notes"])


def test_get_errata_accepts_an_integer_revision_value(server):
    as_text = call(server, "get_errata", chip="ACME100AB", silicon_revision="2")
    as_int = call(server, "get_errata", chip="ACME100AB", silicon_revision=2)
    assert as_int["silicon_revision"] == as_text["silicon_revision"] == "B"
    assert as_int["count"] == as_text["count"]
