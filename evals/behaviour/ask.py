"""Call one tool of the MCP server over stdio and print its answer.

This is how the "with MCP" agents in the behaviour pilot reach the server:
the same protocol and tools a client such as Claude Code would use.

    uv run python evals/behaviour/ask.py check_before_coding \
        '{"chip": "STM32C071", "peripheral": "rtc", "silicon_revision": "Z"}'
"""

from __future__ import annotations

import asyncio
import json
import sys


async def ask(tool: str, args: dict) -> str:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    params = StdioServerParameters(
        command=sys.executable, args=["-m", "mcu_errata_mcp.core.server"]
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        res = await session.call_tool(tool, args)
        return res.content[0].text if res.content else ""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__)
        return 2
    print(asyncio.run(ask(argv[0], json.loads(argv[1]))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
