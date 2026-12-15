# Espressif importer

Builds `data/espressif/<family>/` from
[espressif/esp-chip-errata](https://github.com/espressif/esp-chip-errata) for
the chips: ESP32, ESP32-S3, ESP32-C3, ESP32-S2, ESP32-C6, ESP32-H2, ESP32-P4, ESP32-C5, ESP32-C61, ESP32-S31 and ESP32-C2 (ESP8684). Background and the source format
are in [NOTES.md](NOTES.md).

## How it works

| Comes from the vendor source, on every run | Comes from `editorial/<target>.yaml`, written by hand |
| --- | --- |
| errata number (`vendor_ref`, `source.section`) | `title`, `description_summary` |
| affected revisions (description `tags`, checked against the summary table) | `trigger_conditions` |
| fixed revision (`Solution` section) | `workaround` (status, summary, steps) |
| document title, version, date (`.lbcf.yml`, checked against the revision history) | `detectability`, `peripheral`, `tags` |
| revision names and eFuse fields (chip identification table) | `unverified_fields` |

Vendor text is never copied into the output. Each editorial entry records the
SHA-256 of the source file it was written against (`reviewed_source`). If the
vendor edits that file, the run reports the entry as **STALE**.

## Usage

```sh
git clone https://github.com/espressif/esp-chip-errata /tmp/esp-chip-errata

# Report what would change (new / changed / removed records, stale or missing editorial)
uv run python importers/espressif/esp_errata_import.py --source /tmp/esp-chip-errata

# Write data/espressif/...
uv run python importers/espressif/esp_errata_import.py --source /tmp/esp-chip-errata --write

# Check the result like CI does
uv run mcu-errata-mcp-validate data
```

To check whether the data is current without keeping a checkout, `--fetch`
clones the latest upstream (`master`, or a given branch or tag) into a
temporary directory and runs the same report:

```sh
uv run python importers/espressif/esp_errata_import.py --fetch          # latest master
uv run python importers/espressif/esp_errata_import.py --fetch v1.4     # a tag or branch
```

Exit status: 0 when everything is current, 1 when something needs a person
(STALE, MISSING EDITORIAL, ORPHAN or NEEDS NOTE entries), 2 for parse errors, a failed clone or a source
that contradicts itself (for example, tags that disagree with the summary table).

## When the vendor updates the errata

1. Pull the source and run the report.
2. **MISSING EDITORIAL**: a new erratum. Read it, add an entry to
   `editorial/<target>.yaml` in your own words, then stamp it.
3. **STALE**: the source file changed. Diff it upstream (`git log -p` on the
   `.rst`), update the entry if needed, then stamp it:
   `--stamp esp32/gpio-edge-interrupts` (shared files: `--stamp shared/<name>`,
   which stamps every target that uses it).
4. **ORPHAN**: an entry whose source file is gone. Remove the entry. The record
   then shows up as REMOVED.
5. Run with `--write`, validate, and list the changes in the PR.

## Classification rules

- `detectability: static`: whether code is exposed can be seen in source or
  configuration (it uses the peripheral mode, register or sleep setting
  involved).
- `revision_check`: every program on an affected revision is exposed (for
  example, brown-out reset on ESP32 v0.0).
- `documentation_only`: neither, so a person has to judge. Examples: board
  design (flash start-up time), manufacturing batch (date code), runtime timing
  between cores.
- Borderline classifications carry `detectability` in `unverified_fields`.
- `fixed_in_revision` is `null` when the document says "No fix", when the fix
  is promised for the next chip revision (no released revision has it), when
  the fix is only in ESP-IDF, or when only some batches are fixed. If the importer
  cannot read the Solution text, it also adds `fixed_in_revision` to
  `unverified_fields`.

## Data report: unverified fields and source links

`data_report.py` reads `data/espressif/` and changes nothing.

```sh
# Unverified fields per chip, and the link checks that need no network
uv run python importers/espressif/data_report.py

# Also check that each archive_url file exists at the pinned commit, and that
# each errata page url names the same file (needs a full checkout, not --depth 1)
uv run python importers/espressif/data_report.py --source /tmp/esp-chip-errata

# Also request every URL (needs network to docs.espressif.com and github.com)
uv run python importers/espressif/data_report.py --online

# The table below
uv run python importers/espressif/data_report.py --format markdown
```

Exit status: 0 when the link checks that ran passed, 1 when one failed, 2 on
usage errors. Unverified fields are reported but never fail the run.

Fields that could not be confirmed from the source (current data; a test keeps
this table in step with `data/espressif/`):

<!-- unverified-table:start -->
| Family | Records | Records with unverified fields | Fields | Revision map |
| --- | ---: | ---: | --- | --- |
| esp32 | 33 | 3 | detectability (2), fixed_in_revision (1) | none |
| esp32c2 | 3 | 1 | detectability (1) | none |
| esp32c3 | 4 | 1 | detectability (1) | none |
| esp32c5 | 6 | 0 | none | none |
| esp32c6 | 10 | 1 | detectability (1) | none |
| esp32c61 | 1 | 0 | none | none |
| esp32h2 | 16 | 1 | detectability (1) | none |
| esp32p4 | 16 | 0 | none | none |
| esp32s2 | 9 | 0 | none | none |
| esp32s3 | 9 | 1 | detectability (1) | none |
| esp32s31 | 5 | 0 | none | none |
| **all** | 112 | 8 | detectability (7), fixed_in_revision (1) | |
<!-- unverified-table:end -->

## Tests

```sh
uv run pytest importers/espressif/tests
```

The tests build a small **fake** source tree and fake data. CI runs them with
the rest of the suite (`testpaths` in `pyproject.toml`). Nothing in them uses
the network.
