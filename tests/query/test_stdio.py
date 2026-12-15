"""End to end: the installed server over stdio, as an MCP client sees it.

Starts ``python -m mcu_errata_mcp.core.server`` on the fake fixtures and talks to
it with the MCP client. This checks what unit tests cannot: that the query
extension is found through its entry point in the installed package, that its
tools and prompt are listed, and that answers survive JSON serialisation.
"""

import asyncio
import json
import sys
from importlib.metadata import version

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcu_errata_mcp.query.prompts import PROMPT_NAME

from .conftest import QUERY_FIXTURES


async def _session_run():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcu_errata_mcp.core.server", "--data-dir", str(QUERY_FIXTURES)],
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as session,
    ):
        init = await session.initialize()
        tools = {t.name for t in (await session.list_tools()).tools}
        prompts = {p.name for p in (await session.list_prompts()).prompts}
        check = await session.call_tool(
            "check_before_coding",
            {"chip": "FK32", "peripheral": "uart", "silicon_revision": "301"},
        )
        bad = await session.call_tool(
            "check_before_coding", {"chip": "NOPE1", "peripheral": "adc"}
        )
        search = await session.call_tool("search_errata", {"query": "UART-9.3"})
        prompt = await session.get_prompt(
            PROMPT_NAME, {"chip": "FK32", "peripheral": "uart"}
        )
        return init, tools, prompts, check, bad, search, prompt


def test_server_over_stdio():
    init, tools, prompts, check, bad, search, prompt = asyncio.run(
        asyncio.wait_for(_session_run(), 60)
    )

    # serverInfo carries the installed package version, not an empty string.
    assert init.server_info.name == "mcu-errata-mcp"
    assert init.server_info.version == version("mcu-errata-mcp")

    assert {"check_before_coding", "search_errata"} <= tools
    assert PROMPT_NAME in prompts

    assert not check.is_error
    out = json.loads(check.content[0].text)
    assert out["silicon_revision"] == "v3.1"
    assert out["count"] >= 1 and all(e["source"] for e in out["errata"])

    assert bad.is_error and "unknown chip" in bad.content[0].text

    found = json.loads(search.content[0].text)
    assert [r["id"] for r in found["results"]] == ["fakesp-fk32-usart-fake-old-silicon"]

    text = prompt.messages[0].content.text
    assert 'check_before_coding(chip="FK32", peripheral="uart")' in text
