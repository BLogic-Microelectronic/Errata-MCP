"""The core tools publish a specific outputSchema and lose nothing in structuredContent.

The server builds outputSchema from each tool's return type (src/core/schemas.py)
and fills structuredContent by validating the answer against it, silently
dropping keys the type does not declare. These tests call the tools on every
chip, revision and erratum in the bundled data and compare the structured answer
with the text answer.
"""

import asyncio
import json
import typing

import pytest
from mcu_errata_mcp.core import build_server, load_dataset, schemas
from mcu_errata_mcp.core.models import (
    Detectability,
    IdEncoding,
    Impact,
    WorkaroundStatus,
)

CORE_TOOLS = ("list_chips", "get_errata", "get_workaround")


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def server(dataset):
    srv, _ = build_server(dataset, extensions=[])
    return srv


def _call(server, name, args):
    result = asyncio.run(server.call_tool(name, args))
    assert not result.is_error, result.content[0].text
    full = json.loads(result.content[0].text)
    assert result.structured_content == full
    return full


def test_output_schemas_name_the_answer_fields(server):
    tools = {t.name: t for t in asyncio.run(server.list_tools())}
    expected = {
        "list_chips": {"chips", "count"},
        "get_errata": {"chip", "silicon_revision", "peripheral", "count", "errata", "notes"},
        "get_workaround": {"id", "workaround", "source", "detectability"},
    }
    for name in CORE_TOOLS:
        schema = tools[name].output_schema
        assert schema["type"] == "object", name
        assert expected[name] <= set(schema["properties"]), name
        assert "$defs" not in schema, name  # top-level fields only (compact_output_schema)


def test_tools_list_stays_small(server):
    """tools/list may go to the model in every session: keep it near 2,500 tokens."""
    listed = [t.model_dump(exclude_none=True, by_alias=True) for t in asyncio.run(server.list_tools())]
    assert len(json.dumps(listed, separators=(",", ":"))) < 10_000


def test_compact_output_schema_keeps_top_level_fields():
    from mcu_errata_mcp.core.extensions import compact_output_schema

    full = {
        "$defs": {"Item": {"type": "object", "properties": {"x": {"type": "string"}}}},
        "type": "object",
        "title": "Answer",
        "description": "Answer of t.",
        "properties": {
            "items": {"type": "array", "items": {"$ref": "#/$defs/Item"}, "title": "Items"},
            "chip": {"anyOf": [{"$ref": "#/$defs/Item"}, {"type": "null"}]},
            "kind": {"type": "string", "enum": ["a", "b"], "title": "Kind"},
            "notes": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["items", "kind"],
    }
    assert compact_output_schema(full) == {
        "type": "object",
        "description": "Answer of t.",
        "properties": {
            "items": {"type": "array", "items": {"type": "object"}},
            "chip": {"type": ["object", "null"]},
            "kind": {"type": "string", "enum": ["a", "b"]},
            "notes": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["items", "kind"],
    }


def test_literal_values_follow_the_model_enums():
    assert set(typing.get_args(schemas.Detectability)) == {d.value for d in Detectability}
    assert set(typing.get_args(schemas.WorkaroundStatus)) == {w.value for w in WorkaroundStatus}
    assert set(typing.get_args(schemas.Impact)) == {i.value for i in Impact}
    assert set(typing.get_args(schemas.IdEncoding)) == {e.value for e in IdEncoding}


def test_list_chips_keeps_every_key(server, dataset):
    answer = _call(server, "list_chips", {})
    assert answer["count"] == len(dataset.chips())


def test_get_errata_keeps_every_key(server, dataset):
    for chip in dataset.chips():
        part = chip.part_numbers[0]
        _call(server, "get_errata", {"chip": part})  # short entries for large chips
        for peripheral in dataset.peripherals(chip):
            _call(server, "get_errata", {"chip": part, "peripheral": peripheral})
        for rev in chip.revisions:
            _call(server, "get_errata", {"chip": part, "silicon_revision": rev.name})


def test_get_workaround_keeps_every_key(server, dataset):
    for chip in dataset.chips():
        for record in dataset.records_for_chip(chip):
            _call(server, "get_workaround", {"errata_id": record.id})
