# Core interface (schema v0.2)

What `src/core` offers to `src/query` and other extensions. Frozen at
`schema/v0.1` (PR #1); v0.2 adds to it without removing or renaming anything
(see `SCHEMA_PROPOSALS.md`). It changes only with explicit maintainer approval.
Import everything from `mcu_errata_mcp.core`.

## Loading data

```python
load_dataset(data_dir: str | Path | None = None) -> ErrataDataset
default_data_dir() -> Path          # $MCU_ERRATA_MCP_DATA_DIR, else bundled data/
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
dataset.resolve_revision(chip: ChipInfo, id_value: str | int) -> SiliconRevision | None  # e.g. REV_ID 0x1000; honours id_encoding; None when several revisions share the value
dataset.revisions_for_id_value(chip: ChipInfo, id_value: str | int) -> list[SiliconRevision]  # every revision with that value (P13)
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

## Reading what an agent typed (P12)

`find_chip` and `resolve_revision` compare exactly. The core tools and the
query layer read loose input through these instead (`src/core/resolve.py`):

```python
resolve_chip(dataset, query: str) -> ChipInfo
    # "esp32s3" and "ESP32-S3-WROOM-1" -> the ESP32-S3 group; "esp32c2" ->
    # ChipNotCoveredError (a series without data, not the shorter ESP32 group);
    # a tie -> AmbiguousChipError, whose device_ids name each candidate's
    # device id; "0x433" or "DEV_ID 0x433" -> the group with that device_id (P16)
resolve_revision(dataset, chip, value: str | int) -> SiliconRevision
    # name or alias ("v3.1", "Z", "rev Z"), the value read from the chip
    # ("0x1001"), ESP-IDF's MXX integer (301) or a copied esptool line;
    # a bare number below 100 on a vM.X chip -> AmbiguousRevisionError
    # a register value that several revisions share ("0x100F" on STM32F4: Y and 4)
    # -> SharedRevisionValueError, which names them
read_revision(dataset, chip, value) -> RevisionReading(revision, label, note)
    # like resolve_revision, but answers a shared value when the data lists the
    # same errata for each revision (label "Y or 4", note citing the table)
record_applies_to_part(record, query: str, chip) -> bool
    # False when the record lists only some parts of the group and the query
    # names another one (ES0182 Ethernet errata and "STM32F405RG")
chips_in_text(dataset, text: str) -> ChipsInText   # chip names among free-text words
```

`ChipNotCoveredError` and `FamilyNameError` (a family name such as "STM32F4",
with the family's chip groups listed) are `UnknownChipError`s; `AmbiguousRevisionError` is an
`UnknownRevisionError`, and `SharedRevisionValueError` and `EcoRevisionError`
(an Espressif "ECO3" given for a vM.X revision) are `AmbiguousRevisionError`s. A new tool that takes a chip or a revision from an
agent should use these, so every tool reads input the same way.

`SCHEMA_VERSION` is `"0.2"`; `SUPPORTED_SCHEMA_VERSIONS` is `("0.1", "0.2")`.

## Types (frozen dataclasses, `to_dict()` on each)

- `ErrataRecord`: the schema fields, including v0.2 `partially_affected_revisions`,
  `partially_affected_note` and `impact: Impact | None`; `summary()` gives the
  compact view for list answers (id, title, peripheral, revisions, fixed_in,
  detectability, workaround_status, citation, source_url, and when present
  partially_affected_revisions/note, impact, handled_by, unverified_fields).
- `SourceRef` with `citation()` and `document_ids()` (v0.2 adds `archive_url`; P17 adds `document_aliases`), `Workaround` (v0.2
  adds `handled_by: tuple[HandledBy, ...]`), `HandledBy`, `Detectability`,
  `WorkaroundStatus`, `Impact`.
- `RevisionMap` (v0.2 adds `excluded_part_prefixes`, `id_encoding: IdEncoding`
  and `excludes(part)`), `SiliconRevision`, `IdSource`, `IdEncoding` (`raw`, `major_minor_mxx`,
  `build_code_letter`; `build_code_letter()` reads a Nordic build code).
- `ChipInfo`: one revision map plus `errata_count`; `key` is a stable id.

## Adding MCP tools from another module

An extension is `register(ctx: ExtensionContext) -> None`, declared as an entry
point in the `mcu_errata_mcp.extensions` group. The query layer is already declared
in `pyproject.toml` as `query = "mcu_errata_mcp.query:register"`, so it only needs
`src/query/__init__.py` to define `register`.
Entry points in the group used before the rename, `errata_guard.extensions`,
are still loaded unless the new group has one with the same name.

```python
from mcu_errata_mcp.core import ExtensionContext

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
- The example uses `find_chip` for brevity; a real tool should call
  `resolve_chip` / `resolve_revision` (see above).
- Core tools `list_chips`, `get_errata`, `get_workaround` are registered by
  the core (`src/core/tools.py`); their names cannot be reused.
- `list_chips` answers in pages: `offset` and `limit` (default 100 short or
  25 full entries, at most 200) in, `count` (all matches), `offset` and, while
  more remain, `next_offset` out. A tool that needs every chip group should
  call `dataset.chips()` directly instead.
  A duplicate tool name raises `ToolConflictError`.
- Tools are marked read-only by default.
- A tool annotated to return a `dict` or a `TypedDict` sends its answer as
  compact JSON text (no indentation) and as `structuredContent`. Annotate with a
  `TypedDict` to publish an `outputSchema` that names the fields; the core
  tools' types are in `src/core/schemas.py`.
- If an extension fails to import or register, it is logged, its tools are
  removed and the server starts without it.
- `build_server(dataset, extensions=[("name", lambda: register)])` registers an
  extension directly, for tests.

After adding `src/query/` for the first time, run `uv sync --reinstall-package mcu-errata-mcp`
so the editable install picks the new package up.
