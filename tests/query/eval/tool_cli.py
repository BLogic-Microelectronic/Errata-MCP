#!/usr/bin/env python3
"""mcu-errata-mcp's MCP tools as a shell command, for agents that cannot use MCP.

The fallback eval (see README.md) gives a coding agent this command instead of
the MCP server. It calls the same tool functions the server registers and
prints their JSON result, so the agent sees the same answers.

Usage::

    uv run python tests/query/eval/tool_cli.py list
    uv run python tests/query/eval/tool_cli.py check_before_coding \\
        chip=ESP32 peripheral=gpio silicon_revision=v3.1
    uv run python tests/query/eval/tool_cli.py search_errata query="adc dma" chip=ESP32-C3
"""

from __future__ import annotations

import json
import sys
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.core.tools import make_core_tools
from mcu_errata_mcp.query import make_query_tools

TOOLS = ("check_before_coding", "search_errata", "get_errata", "get_workaround")


def _tools() -> dict[str, Any]:
    dataset = load_dataset()
    tools = {**make_core_tools(dataset), **make_query_tools(dataset)}
    return {name: tools[name] for name in TOOLS}


def parse_args(args: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for arg in args:
        key, sep, value = arg.partition("=")
        if not sep or not key:
            raise ValueError(f"expected name=value, got {arg!r}")
        out[key] = int(value) if key == "limit" else value
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    tools = _tools()
    if not argv or argv[0] in ("list", "-h", "--help"):
        for name, fn in tools.items():
            print(f"{name}: {(fn.__doc__ or '').strip().splitlines()[0]}")
        return 0
    name, *rest = argv
    if name not in tools:
        print(f"unknown tool {name!r}; tools: {', '.join(tools)}", file=sys.stderr)
        return 2
    try:
        result = tools[name](**parse_args(rest))
    except (ToolError, TypeError, ValueError) as e:  # shown as MCP shows errors
        print(json.dumps({"error": str(e)}, indent=2))
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
