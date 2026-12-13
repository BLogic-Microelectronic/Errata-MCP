"""errata-guard query layer: revision resolution, check_before_coding, search_errata.

Loaded by the server through the ``errata_guard.extensions`` entry point
(``query = "errata_guard.query:register"`` in pyproject.toml).
"""

from __future__ import annotations

from errata_guard.core import ExtensionContext
from errata_guard.core.resolve import (
    AmbiguousRevisionError,
    ChipNotCoveredError,
    resolve_chip,
    resolve_revision,
)

from .prompts import register_prompts
from .tools import make_query_tools

__all__ = [
    "AmbiguousRevisionError",
    "ChipNotCoveredError",
    "make_query_tools",
    "register",
    "resolve_chip",
    "resolve_revision",
]


def register(ctx: ExtensionContext) -> None:
    """Add the query tools and the coding-workflow prompt to the server."""
    for name, fn in make_query_tools(ctx.dataset).items():
        ctx.add_tool(fn, name=name)
    register_prompts(ctx.server)
