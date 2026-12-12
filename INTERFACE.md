# Core interface (schema v0.2)

What `src/core` offers to `src/query` and other extensions. Frozen at
`schema/v0.1` (PR #1); v0.2 adds to it without removing or renaming anything
(see `SCHEMA_PROPOSALS.md`). It changes only with explicit maintainer approval.
Import everything from `errata_guard.core`.

## Loading data

```python
load_dataset(data_dir: str | Path | None = None) -> ErrataDataset
default_data_dir() -> Path          # $ERRATA_GUARD_DATA_DIR, else bundled data/
```

`load_dataset` validates every file and raises `DataValidationError` (with a
`problems: list[ValidationProblem]`) listing all problems at once.

## ErrataDataset (read-only)

```python
dataset.records: tuple[ErrataRecord, ...]           # sorted by id
dataset.revision_maps: tuple[RevisionMap, ...]
dataset.chips(vendor: str | None = None) -> list[ChipInfo]
dataset.find_chips(part_number: str) -> list[ChipInfo]  # most specific match first, exclusions applied
dataset.find_chip(part_number: str) -> ChipInfo     # most specific match; raises UnknownChipError / AmbiguousChipError (tie)
dataset.known_part_numbers() -> list[str]
dataset.get_revision(chip: ChipInfo, name: str) -> SiliconRevision        # name or alias; raises UnknownRevisionError
dataset.resolve_revision(chip: ChipInfo, id_value: str | int) -> SiliconRevision | None  # e.g. REV_ID 0x1000; honours id_encoding
dataset.get_record(errata_id: str) -> ErrataRecord | None
dataset.records_for_chip(chip, *, silicon_revision: str | None = None,
                         peripheral: str | None = None) -> list[ErrataRecord]  # peripheral: canonical name or synonym
dataset.peripherals(chip: ChipInfo) -> list[str]
```

Helpers: `part_matches(query, pattern)`, `patterns_overlap(a, b)`,
`match_specificity(query, pattern) -> int | None` (fixed characters matched),
`chip_match(chip, query) -> int | None` (best specificity, exclusions applied),
`normalize_id_value(value, encoding="raw") -> str | None` (`"0x1000"`, `"4096"`
and `4096` compare equal; `"3.0"` and `"v3.0"` compare equal; with
`"major_minor_mxx"`, `301` gives `"v3.1"` and values below 100 give `None`).

Peripheral vocabulary: `canonical_peripheral(name) -> str | None` (`"twai"` ->
`"can"`, unknown -> `None`) and `peripheral_vocabulary() -> PeripheralVocabulary`
(`canonical_names`, `canonical(name)`, `is_canonical(name)`, `synonyms`).

`SCHEMA_VERSION` is `"0.2"`; `SUPPORTED_SCHEMA_VERSIONS` is `("0.1", "0.2")`.

## Types (frozen dataclasses, `to_dict()` on each)

- `ErrataRecord`: the schema fields, including v0.2 `partially_affected_revisions`,
  `partially_affected_note` and `impact: Impact | None`; `summary()` gives the
  compact view for list answers (id, title, peripheral, revisions, fixed_in,
  detectability, workaround_status, citation, source_url, and when present
  partially_affected_revisions/note, impact, handled_by, unverified_fields).
- `SourceRef` with `citation()` (v0.2 adds `archive_url`), `Workaround` (v0.2
  adds `handled_by: tuple[HandledBy, ...]`), `HandledBy`, `Detectability`,
  `WorkaroundStatus`, `Impact`.
- `RevisionMap` (v0.2 adds `excluded_part_prefixes`, `id_encoding: IdEncoding`
  and `excludes(part)`), `SiliconRevision`, `IdSource`, `IdEncoding`.
- `ChipInfo`: one revision map plus `errata_count`; `key` is a stable id.

## Adding MCP tools from another module

An extension is `register(ctx: ExtensionContext) -> None`, declared as an entry
point in the `errata_guard.extensions` group. The query layer is already declared
in `pyproject.toml` as `query = "errata_guard.query:register"`, so it only needs
`src/query/__init__.py` to define `register`.

```python
from errata_guard.core import ExtensionContext

def register(ctx: ExtensionContext) -> None:
    @ctx.tool(description="Decode a revision ID read from the chip.")
    def decode_revision(part_number: str, id_value: str) -> dict:
        chip = ctx.dataset.find_chip(part_number)
        rev = ctx.dataset.resolve_revision(chip, id_value)
        return {"revision": rev.name if rev else None,
                "source": chip.revision_map.source.citation(),
                "source_url": chip.revision_map.source.url}
```

- `ctx.dataset` is the loaded data; `ctx.server` gives the MCP server for
  resources or prompts; tools must go through `ctx.tool` / `ctx.add_tool`.
- Core tools `list_chips`, `get_errata`, `get_workaround` are registered by
  the core (`src/core/tools.py`); their names cannot be reused.
  A duplicate tool name raises `ToolConflictError`.
- Tools are marked read-only by default.
- If an extension fails to import or register, it is logged, its tools are
  removed and the server starts without it.
- `build_server(dataset, extensions=[("name", lambda: register)])` registers an
  extension directly, for tests.

After adding `src/query/` for the first time, run `uv sync --reinstall-package errata-guard`
so the editable install picks the new package up.
