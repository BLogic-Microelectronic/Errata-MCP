import asyncio

from mcu_errata_mcp.core import CORE_TOOL_NAMES, ExtensionContext, build_server


def _tool_names(server) -> set[str]:
    return {t.name for t in asyncio.run(server.list_tools())}


def test_extension_adds_tools(dataset):
    def register(ctx: ExtensionContext) -> None:
        @ctx.tool(description="Count chips.")
        def count_chips() -> dict:
            return {"count": len(ctx.dataset.chips())}

    server, results = build_server(dataset, extensions=[("demo", lambda: register)])
    assert results[0].ok and results[0].tools == ["count_chips"]
    assert "count_chips" in _tool_names(server)
    tool = next(t for t in asyncio.run(server.list_tools()) if t.name == "count_chips")
    assert tool.annotations.read_only_hint is True
    out = asyncio.run(server.call_tool("count_chips", {}))
    # A dict answer goes out as compact JSON text and as structured content.
    assert out.content[0].text == '{"count":1}'
    assert out.structured_content == {"count": 1}


def test_core_tool_names_are_reserved(dataset):
    def register(ctx: ExtensionContext) -> None:
        ctx.add_tool(lambda: {}, name=CORE_TOOL_NAMES[0])

    server, results = build_server(dataset, extensions=[("bad", lambda: register)])
    assert not results[0].ok
    assert "ToolConflictError" in results[0].error


def test_conflict_between_extensions_rolls_back_second(dataset):
    def first(ctx):
        ctx.add_tool(lambda: {}, name="shared")

    def second(ctx):
        ctx.add_tool(lambda: {}, name="only_second")
        ctx.add_tool(lambda: {}, name="shared")

    server, results = build_server(
        dataset, extensions=[("first", lambda: first), ("second", lambda: second)]
    )
    assert [r.ok for r in results] == [True, False]
    names = _tool_names(server)
    assert "shared" in names
    assert "only_second" not in names  # failed extension leaves nothing behind


def test_broken_import_does_not_stop_server(dataset):
    def broken_loader():
        raise ImportError("no module named mcu_errata_mcp.query")

    server, results = build_server(dataset, extensions=[("query", broken_loader)])
    assert not results[0].ok
    assert server.name == "mcu-errata-mcp"


def test_default_discovery_tolerates_missing_query_layer(dataset):
    # The query entry point is declared in pyproject.toml; until src/query
    # exists it fails to import and is skipped.
    server, results = build_server(dataset)
    assert any(r.name == "query" for r in results)


def test_resolver_is_part_of_the_core_interface(dataset):
    import mcu_errata_mcp.core as core
    import mcu_errata_mcp.query.resolve as legacy

    for name in ("resolve_chip", "resolve_revision", "record_applies_to_part", "chips_in_text"):
        assert name in core.__all__
        assert getattr(core, name) is getattr(legacy, name)
    chip = core.resolve_chip(dataset, "acme100ab")
    assert chip.part_numbers == ("ACME100xx", "ACME101xx")
    assert core.resolve_revision(dataset, chip, "rev B").name == "B"
