"""How other modules add MCP tools to the mcu-errata-mcp server.

An extension is a function ``register(ctx: ExtensionContext) -> None``. It is
found through the ``mcu_errata_mcp.extensions`` entry-point group (the query layer
is declared in pyproject.toml as ``query = "mcu_errata_mcp.query:register"``) or
passed to ``build_server(extensions=...)`` directly, e.g. in tests.

Example (src/query/__init__.py)::

    from mcu_errata_mcp.core import ExtensionContext

    def register(ctx: ExtensionContext) -> None:
        @ctx.tool(description="Decode a DBGMCU_IDCODE value into chip and revision.")
        def decode_idcode(part_number: str, rev_id: str) -> dict:
            chip = ctx.dataset.find_chip(part_number)
            rev = ctx.dataset.resolve_revision(chip, rev_id)
            ...

Rules enforced here:
- tools go through ``ctx.tool`` / ``ctx.add_tool`` so names are checked;
- a tool name used twice (by the core or by another extension) raises
  ToolConflictError instead of silently replacing a tool;
- tools are marked read-only by default (the server never changes anything);
- a tool that returns a dict (or a TypedDict) sends its answer as compact JSON
  text next to the structured answer, which keeps agents' context small;
- the published outputSchema is cut to the answer's top-level fields
  (``compact_output_schema``), because clients may send tools/list to the
  model in every session; answers are still checked against the full return
  type on the server;
- an extension that fails to import or register is logged and skipped, so one
  broken extension never takes the server down. Its tools are all removed.
"""

from __future__ import annotations

import inspect
import json
import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import wraps
from importlib.metadata import entry_points
from typing import Any, TypeVar, get_origin

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from typing_extensions import get_type_hints, is_typeddict

from .errors import ToolConflictError
from .loader import ErrataDataset

log = logging.getLogger(__name__)

EXTENSION_GROUP = "mcu_errata_mcp.extensions"
# The group name before the rename; extensions registered under it still load.
LEGACY_EXTENSION_GROUP = "errata_guard.extensions"

Extension = Callable[["ExtensionContext"], None]
F = TypeVar("F", bound=Callable[..., Any])

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)


def _returns_mapping(fn: Callable[..., Any]) -> bool:
    """True when ``fn`` is annotated to return a dict or a TypedDict."""
    try:
        ann = get_type_hints(fn).get("return")
    except (NameError, TypeError):  # an annotation that cannot be resolved: leave the tool as it is
        return False
    return ann is dict or get_origin(ann) is dict or is_typeddict(ann)


def _compact_json(fn: F) -> F:
    """Send a dict answer as compact JSON text instead of the SDK's indented JSON.

    The SDK writes the text content with an indent of 2, which makes a large
    answer about a third longer for no gain to an agent. The wrapper returns a
    CallToolResult with the same answer as compact text and as structured
    content; the SDK still checks the structured content against the tool's
    outputSchema, built from ``fn``'s return annotation (``wraps`` keeps it).
    """
    if inspect.iscoroutinefunction(fn) or not _returns_mapping(fn):
        return fn

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        result = fn(*args, **kwargs)
        if not isinstance(result, dict):
            return result
        text = json.dumps(result, ensure_ascii=False, separators=(",", ":"), default=str)
        return CallToolResult(content=[TextContent(type="text", text=text)], structured_content=result)

    return wrapper  # type: ignore[return-value]


def _compact_property(prop: dict[str, Any]) -> dict[str, Any]:
    """One top-level property: its type, enum and description, nested shapes left open."""
    if "$ref" in prop:
        out: dict[str, Any] = {"type": "object"}
    elif "anyOf" in prop:
        types: list[str] = []
        for option in prop["anyOf"]:
            t = "object" if "$ref" in option else option.get("type")
            if isinstance(t, str) and t not in types:
                types.append(t)
        out = {"type": types[0] if len(types) == 1 else types} if types else {}
    else:
        out = {k: prop[k] for k in ("type", "enum") if k in prop}
        if prop.get("type") == "array":
            items = prop.get("items", {})
            out["items"] = {"type": "object"} if "$ref" in items or "anyOf" in items else {
                k: items[k] for k in ("type", "enum") if k in items
            }
    if "description" in prop:
        out["description"] = prop["description"]
    return out


def compact_output_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """The answer's top-level fields only: types, enums and which are required.

    Nested entries (an erratum, a chip, a revision) are published as plain
    objects. The full shape stays in the tool's return type (src/core/schemas.py,
    src/query/schemas.py), which the SDK checks each answer against.
    """
    out: dict[str, Any] = {
        "type": "object",
        "properties": {
            name: _compact_property(prop) for name, prop in schema.get("properties", {}).items()
        },
    }
    if schema.get("required"):
        out["required"] = list(schema["required"])
    if schema.get("description"):
        out["description"] = schema["description"]
    return out


class ToolRegistry:
    """Tracks which tool names are taken and by whom, on one server."""

    def __init__(self, server: MCPServer):
        self.server = server
        self.owners: dict[str, str] = {}

    def add(
        self,
        owner: str,
        fn: Callable[..., Any],
        *,
        name: str | None = None,
        title: str | None = None,
        description: str | None = None,
        annotations: ToolAnnotations | None = None,
    ) -> str:
        tool_name = name or fn.__name__
        if tool_name in self.owners:
            raise ToolConflictError(
                f"tool {tool_name!r} from {owner!r} is already registered by "
                f"{self.owners[tool_name]!r}"
            )
        self.server.add_tool(
            _compact_json(fn),
            name=tool_name,
            title=title,
            description=description,
            annotations=annotations or READ_ONLY,
        )
        tool = self.server._tool_manager.get_tool(tool_name)  # the SDK has no public setter
        if tool is not None and tool.fn_metadata.output_schema is not None:
            tool.fn_metadata.output_schema = compact_output_schema(tool.fn_metadata.output_schema)
        self.owners[tool_name] = owner
        return tool_name

    def remove_owner(self, owner: str) -> None:
        for tool_name in [n for n, o in self.owners.items() if o == owner]:
            self.server.remove_tool(tool_name)
            del self.owners[tool_name]


class ExtensionContext:
    """What an extension gets: the data set and a way to add tools."""

    def __init__(self, name: str, dataset: ErrataDataset, registry: ToolRegistry):
        self.name = name
        self._dataset = dataset
        self._registry = registry

    @property
    def dataset(self) -> ErrataDataset:
        """The loaded, validated data set (read-only)."""
        return self._dataset

    @property
    def server(self) -> MCPServer:
        """The underlying MCP server, for resources or prompts. Add tools via ``tool``."""
        return self._registry.server

    def tool(
        self,
        name: str | None = None,
        *,
        title: str | None = None,
        description: str | None = None,
        annotations: ToolAnnotations | None = None,
    ) -> Callable[[F], F]:
        """Decorator that registers a function as an MCP tool."""

        def decorator(fn: F) -> F:
            self.add_tool(fn, name=name, title=title, description=description, annotations=annotations)
            return fn

        return decorator

    def add_tool(
        self,
        fn: Callable[..., Any],
        *,
        name: str | None = None,
        title: str | None = None,
        description: str | None = None,
        annotations: ToolAnnotations | None = None,
    ) -> str:
        """Register ``fn`` as an MCP tool and return its name."""
        return self._registry.add(
            self.name, fn, name=name, title=title, description=description, annotations=annotations
        )


@dataclass
class ExtensionResult:
    name: str
    ok: bool
    tools: list[str] = field(default_factory=list)
    error: str | None = None


def discover_extensions() -> list[tuple[str, Callable[[], Extension]]]:
    """Entry points in the ``mcu_errata_mcp.extensions`` group, as (name, loader) pairs.

    Entry points in the group used before the rename (``errata_guard.extensions``)
    are loaded too, unless the new group has one with the same name.
    """
    found = [(ep.name, ep.load) for ep in entry_points(group=EXTENSION_GROUP)]
    names = {name for name, _ in found}
    found += [
        (ep.name, ep.load)
        for ep in entry_points(group=LEGACY_EXTENSION_GROUP)
        if ep.name not in names
    ]
    return found


def load_extensions(
    registry: ToolRegistry,
    dataset: ErrataDataset,
    extensions: Iterable[tuple[str, Callable[[], Extension]]],
) -> list[ExtensionResult]:
    """Import and run each extension; never raises for a broken extension."""
    results = []
    for name, load in extensions:
        try:
            register = load()
            register(ExtensionContext(name, dataset, registry))
        except Exception as exc:  # noqa: BLE001 - isolate every extension failure
            registry.remove_owner(name)
            log.warning("extension %r not loaded: %s: %s", name, type(exc).__name__, exc)
            results.append(ExtensionResult(name, False, error=f"{type(exc).__name__}: {exc}"))
            continue
        tools = sorted(n for n, o in registry.owners.items() if o == name)
        log.info("extension %r loaded with tools %s", name, tools)
        results.append(ExtensionResult(name, True, tools=tools))
    return results
