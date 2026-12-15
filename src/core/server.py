"""The mcu-errata-mcp MCP server.

The core registers list_chips, get_errata and get_workaround; extensions (such
as the query layer) add their own tools through ``mcu_errata_mcp.extensions``.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Callable, Iterable
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from .extensions import Extension, ExtensionResult, ToolRegistry, discover_extensions, load_extensions
from .loader import ErrataDataset, load_bundled_or, load_dataset
from .tools import make_core_tools

CORE_OWNER = "core"
CORE_TOOL_NAMES = ("list_chips", "get_errata", "get_workaround")

INSTRUCTIONS = (
    "mcu-errata-mcp lists known silicon errata (vendor-acknowledged hardware bugs) for "
    "microcontrollers. Before writing code for a peripheral, ask for the errata of the "
    "exact chip and, if known, its silicon revision, and apply the workarounds. Every "
    "answer cites its source document; values listed under unverified_fields are uncertain."
)


def _package_version() -> str:
    """The installed mcu-errata-mcp version, sent to clients as serverInfo.version."""
    try:
        return version("mcu-errata-mcp")
    except PackageNotFoundError:  # running from a source tree that is not installed
        return "0+unknown"


def build_server(
    dataset: ErrataDataset | None = None,
    *,
    extensions: Iterable[tuple[str, Callable[[], Extension]]] | None = None,
) -> tuple[MCPServer, list[ExtensionResult]]:
    """Create the server with core tools and extensions registered.

    ``extensions`` defaults to every entry point in the ``mcu_errata_mcp.extensions``
    group. Pass ``[]`` for none, or ``[("name", lambda: register)]`` in tests.
    """
    ds = dataset if dataset is not None else load_dataset()
    server = MCPServer(name="mcu-errata-mcp", version=_package_version(), instructions=INSTRUCTIONS)
    registry = ToolRegistry(server)
    _register_core_tools(registry, ds)
    exts = discover_extensions() if extensions is None else list(extensions)
    results = load_extensions(registry, ds, exts)
    return server, results


def _register_core_tools(registry: ToolRegistry, dataset: ErrataDataset) -> None:
    for name, fn in make_core_tools(dataset).items():
        registry.add(CORE_OWNER, fn, name=name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mcu-errata-mcp", description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, help="data directory (default: bundled data)")
    parser.add_argument("--no-extensions", action="store_true", help="load core tools only")
    args = parser.parse_args(argv)

    # stdout carries the MCP protocol; logs go to stderr.
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    # The bundled data is schema-checked in CI on every change, so the server
    # skips that step for it at start-up; a data directory of your own is
    # checked in full.
    dataset = load_bundled_or(args.data_dir)
    server, _ = build_server(dataset, extensions=[] if args.no_extensions else None)
    server.run("stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
