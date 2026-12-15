import asyncio
import json
from pathlib import Path

import pytest
from mcu_errata_mcp.core import ErrataDataset, build_server, load_dataset
from mcu_errata_mcp.query import make_query_tools, register

QUERY_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "data"

# Fake vendor series list, shaped like the real Espressif one (see resolve.ESPRESSIF_SERIES).
FAKE_SERIES = {"fakesp": ("FK32", "FK32-S2", "FK32-S3", "FK32-S31")}


@pytest.fixture(scope="session")
def qdata() -> ErrataDataset:
    return load_dataset(QUERY_FIXTURES)


@pytest.fixture(scope="session")
def tools(qdata):
    return make_query_tools(qdata, known_series=FAKE_SERIES)


@pytest.fixture(scope="session")
def server(qdata):
    srv, results = build_server(qdata, extensions=[("query", lambda: register)])
    assert results[0].ok, results[0].error
    return srv


def call(server, name, **args):
    """Call a tool through the MCP server; return (is_error, parsed JSON or text)."""
    result = asyncio.run(server.call_tool(name, args))
    text = result.content[0].text
    try:
        return result.is_error, json.loads(text)
    except json.JSONDecodeError:
        return result.is_error, text
