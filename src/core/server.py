"""The errata-guard MCP server.

Stage 1 sets up the server, the data loading and the extension mechanism. The
core tools (list_chips, get_errata, get_workaround) are added in Stage 3; their
names are reserved now so no extension can take them.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from .extensions import Extension, ExtensionResult, ToolRegistry, discover_extensions, load_extensions
from .loader import ErrataDataset, load_dataset

CORE_OWNER = "core"
CORE_TOOL_NAMES = ("list_chips", "get_errata", "get_workaround")

INSTRUCTIONS = (
    "errata-guard lists known silicon errata (vendor-acknowledged hardware bugs) for "
    "microcontrollers. Before writing code for a peripheral, ask for the errata of the "
    "exact chip and, if known, its silicon revision, and apply the workarounds. Every "
    "answer cites its source document; values listed under unverified_fields are uncertain."
)


def build_server(
    dataset: ErrataDataset | None = None,
    *,
    extensions: Iterable[tuple[str, Callable[[], Extension]]] | None = None,
) -> tuple[MCPServer, list[ExtensionResult]]:
    """Create the server with core tools and extensions registered.

    ``extensions`` defaults to every entry point in the ``errata_guard.extensions``
    group. Pass ``[]`` for none, or ``[("name", lambda: register)]`` in tests.
    """
    ds = dataset if dataset is not None else load_dataset()
    server = MCPServer(name="errata-guard", instructions=INSTRUCTIONS)
    registry = ToolRegistry(server)
    _register_core_tools(registry, ds)
    exts = discover_extensions() if extensions is None else list(extensions)
    results = load_extensions(registry, ds, exts)
    return server, results


def _register_core_tools(registry: ToolRegistry, dataset: ErrataDataset) -> None:
    """Reserve the core tool names. The tools themselves arrive in Stage 3."""
    for name in CORE_TOOL_NAMES:
        registry.owners[name] = CORE_OWNER


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="errata-guard", description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, help="data directory (default: bundled data)")
    parser.add_argument("--no-extensions", action="store_true", help="load core tools only")
    args = parser.parse_args(argv)

    # stdout carries the MCP protocol; logs go to stderr.
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    dataset = load_dataset(args.data_dir)
    server, _ = build_server(dataset, extensions=[] if args.no_extensions else None)
    server.run("stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
