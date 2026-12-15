"""The query tools publish a compact outputSchema and lose nothing in structuredContent.

The server fills structuredContent by validating each answer against the tool's
return type (src/query/schemas.py) and silently drops keys the type does not
declare. These tests call the tools on every chip in the bundled data and on
the query fixtures, and compare the structured answer with the full answer.
"""

import asyncio
import json
import typing

import pytest
from mcu_errata_mcp.core import build_server, load_dataset
from mcu_errata_mcp.core.models import Detectability, Impact, WorkaroundStatus
from mcu_errata_mcp.query import register, schemas

QUERY_TOOLS = ("check_before_coding", "search_errata")


@pytest.fixture(scope="module")
def real_server():
    srv, results = build_server(
        load_dataset(), extensions=[("query", lambda: register)]
    )
    assert results[0].ok, results[0].error
    return srv


def _tools(server):
    return {t.name: t for t in asyncio.run(server.list_tools())}


def _structured_equals_text(server, name, args):
    result = asyncio.run(server.call_tool(name, args))
    assert not result.is_error, result.content[0].text
    full = json.loads(result.content[0].text)
    assert result.structured_content == full
    return full


@pytest.mark.parametrize("name", QUERY_TOOLS)
def test_output_schema_lists_the_answer_fields(server, name):
    schema = _tools(server)[name].output_schema
    assert schema["type"] == "object"
    assert {"chip", "count", "notes"} <= set(schema["properties"])
    assert "count" in schema["required"]
    assert "$defs" not in schema  # top-level fields only; answers still checked in full


def test_literal_values_follow_the_core_enums():
    assert set(typing.get_args(schemas.Detectability)) == {
        d.value for d in Detectability
    }
    assert set(typing.get_args(schemas.WorkaroundStatus)) == {
        w.value for w in WorkaroundStatus
    }
    assert set(typing.get_args(schemas.Impact)) == {i.value for i in Impact}


def test_fixture_answers_keep_every_key(server, qdata):
    for chip in qdata.chips():
        part = chip.part_numbers[0]
        for peripheral in qdata.peripherals(chip):
            _structured_equals_text(
                server, "check_before_coding", {"chip": part, "peripheral": peripheral}
            )
            for rev in chip.revisions:
                _structured_equals_text(
                    server,
                    "check_before_coding",
                    {
                        "chip": part,
                        "peripheral": peripheral,
                        "silicon_revision": rev.name,
                    },
                )
        _structured_equals_text(
            server, "search_errata", {"query": "reset", "chip": part}
        )
    _structured_equals_text(server, "search_errata", {"query": "no such words at all"})


def test_real_answers_keep_every_key(real_server):
    """Every chip group, every peripheral and every revision of the bundled data."""
    ds = load_dataset()
    keys: set[str] = set()
    for chip in ds.chips():
        part = chip.part_numbers[0]
        for peripheral in ds.peripherals(chip):
            out = _structured_equals_text(
                real_server,
                "check_before_coding",
                {"chip": part, "peripheral": peripheral},
            )
            for e in out["errata"]:
                keys |= set(e)
        for rev in chip.revisions:
            peripheral = ds.peripherals(chip)[0]
            _structured_equals_text(
                real_server,
                "check_before_coding",
                {"chip": part, "peripheral": peripheral, "silicon_revision": rev.name},
            )
        out = _structured_equals_text(
            real_server, "search_errata", {"query": "dma", "chip": part, "limit": 50}
        )
        for r in out["results"]:
            keys |= set(r)
    # the optional keys do occur in the data, so the comparison above covers them
    assert {"vendor_ref", "unverified_fields", "impact"} <= keys
