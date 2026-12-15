# Query layer (`mcu_errata_mcp.query`)

Adds two MCP tools and one prompt to the mcu-errata-mcp server, on top of the
core interface (`INTERFACE.md`). The core loads it through the
`mcu_errata_mcp.extensions` entry point.

| Name | Kind | What it is for |
| --- | --- | --- |
| `check_before_coding(chip, peripheral, silicon_revision=None)` | tool | The main call before writing code for a peripheral: errata for that chip and peripheral, most important first, with trigger conditions, workaround steps and the source to cite. |
| `search_errata(query, chip=None, limit=10)` | tool | Free-text search ("twai bus-off", "psram cache"), or exact lookup by errata id, vendor number ("GPIO-3.14") or document and section ("ES0182 2.10.3"; a bare "2.10.3" works when `chip` is given). A chip named in the query ("ESP32-S3 psram") limits the search to that chip; a series without data ("ESP32-C6 psram") is an error. When the query names a peripheral, a note lists that peripheral's errata which the other words filtered out ("uart data lost" still points to the UART FIFO errata). Two words that together name a peripheral count as one ("spi flash", "brown out"). |
| `errata_aware_coding(chip="", peripheral="")` | prompt | Tells a coding agent to call `check_before_coding` first and to cite every applied workaround in a code comment. |

Both tools publish a compact `outputSchema` (the answer's top-level fields;
see `compact_output_schema` in `src/core/extensions.py`) built from the answer
types in `schemas.py` (`CheckBeforeCodingAnswer`, `SearchErrataAnswer`), which
the server still checks every answer against in full, and return
the answer as `structuredContent` too. The server drops from
`structuredContent` any key a type does not declare, so a new key in an
answer needs a field there; `tests/query/test_schemas.py` compares the
structured answer with the full one for every chip, peripheral and revision in
the bundled data.

## Resolving the chip

`resolve.resolve_chip` accepts series names or ESP-IDF targets,
part numbers and module names: `ESP32-S3`, `esp32s3`, `ESP32-S3-WROOM-1`,
`STM32F407VGT6`. It builds on core `find_chips`, which already ranks the most
specific match first and applies revision-map `excluded_part_prefixes`.
Matching is done in three steps:

1. An exact series name wins (case and separators are ignored): `esp32s3`
   is `ESP32-S3`. A family slug alone does not count, because it can be wider
   than the parts a map covers (`stm32f4` vs STM32F405/407).
2. A candidate is dropped when the query starts with a longer, different
   series. The longer series can be another chip group in the data, an
   `excluded_part_prefixes` entry, or one of the Espressif series listed in
   `esp-chip-errata`. Such a query raises `ChipNotCoveredError`, which names
   the series. The ESP32 map excludes `ESP32-C2` (P11; the source files the
   ESP8684 errata under that name, and the C2 group lists both names); the
   vendor series list keeps guarding series a map does not exclude.
3. The most specific remaining pattern wins. Only an exact tie raises
   `AmbiguousChipError`.

## Records for some parts of a group

A chip group can hold records that list only some of its parts. For example,
the Ethernet errata in ES0182 name STM32F407xx only, while the group covers
STM32F405xx and STM32F407xx. When the query names a part outside a record's
parts ("STM32F405RG"), `check_before_coding` and `search_errata(chip=...)`
leave that record out, and a note says how many were left out and for which
parts. A query too general to tell keeps the record.

## Resolving the revision

`resolve.resolve_revision` accepts:

- a revision name or alias, in any case, optionally after "rev" or "revision":
  `v3.1`, `Z`;
- the value read from the chip: STM32 REV_ID `0x1001`, or `3.1` for `v3.1`;
- for chips whose revision map has `id_encoding: major_minor_mxx` (or, in
  older maps, whose revisions are all `vM.X`), ESP-IDF's MXX integer: `301` is
  `v3.1` (`esp_chip_info_t.revision`, `efuse_hal_chip_revision()`).

A bare number below 100 on a `vM.X` chip is rejected as ambiguous, because old
ESP-IDF releases reported only the major number. Unknown values raise an error
that lists the valid revisions. Nothing is guessed.

## Peripheral matching

Synonyms come from the core vocabulary (`schema/peripherals.yaml`):
`can`/`twai`, `usart`/`uart`, `pwm`/`ledc`, `core`/`cpu`, and so on.
`peripherals.py` only adds everyday query words to those groups ("serial",
"usb", "pll", "deep sleep", "interrupt"). A record matches directly when its
`peripheral` is in the group, and as **related** when one of its `tags` is. For
example, ESP32 CPU-3.21 (interrupted UART FIFO read hangs the bus) shows up
under `uart`.

A name that is not in any group is read part by part: ESP-IDF component and
driver names such as `adc_continuous`, `esp_sleep`, `spi_flash_mmap` or
`driver/uart` match every group one of their parts (or two adjacent parts)
names, after a leading `esp`, `driver`, `hal`, `ll` or `soc`. The answer lists
those groups in `peripheral_read_as` and says so in a note.

## Order of results

See `ranking.py`. Without a revision, errata that affect the newest revision
come first. Then:

1. direct matches come before related ones;
2. stated `impact` comes next: permanent hardware damage first, then
   security, data corruption and hang/reset, then functional or unstated,
   then performance, then cosmetic;
3. then `static` before `revision_check` before `documentation_only`;
4. then errata with no workaround before those with a partial or full one.

## Schema v0.2 fields in answers

Each entry carries `impact` when the record has one, and the full `workaround`,
including `handled_by`: software that applies the workaround from a given
release, such as ESP-IDF. When a queried revision is affected only in some
batches (`partially_affected_revisions`), the entry has
`partially_affected_at_this_revision: true` and the vendor's note. A note in
`notes` tells the agent to apply the workaround unless it knows its batch is
unaffected. When the revision map lists `revisions` in `unverified_fields`
(e.g. STM32F405/407 revisions 4-6, whose REV_ID is not confirmed), a note says
so, and a revision without a value shows its own note.

## Tests

`tests/query/` uses the **fake** data in `tests/query/fixtures/`, which
reproduces the naming problems of real vendors. `tests/query/test_real_data.py`
runs the same checks on the bundled Espressif data and is skipped when that
data is absent. `tests/query/test_stdio.py` starts the installed server over
stdio and calls the tools and the prompt with the MCP client.
