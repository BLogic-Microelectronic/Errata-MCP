# Contributing to mcu-errata-mcp

Thanks for helping. mcu-errata-mcp is only useful if every record can be trusted,
so the rules for data are strict.

## Ground rules for data

1. **Never invent anything.** Every record and every revision mapping must come
   from a vendor document you have open. If a value is not in the document, it
   does not go in the file.
2. **Do not copy vendor text.** Write titles, summaries, trigger conditions and
   workarounds in your own words. Link to the document and give the section
   number instead.
3. **Always record the document revision and date.** Vendors update errata
   sheets often; `source.document_revision` and `source.date` say which
   version the record reflects.
4. **Mark what you could not confirm.** List such fields in `unverified_fields`
   (for example `fixed_in_revision` when the document is unclear). The
   number of marks per vendor is fixed in `tests/query/test_unverified_budget.py`:
   a PR that adds marks raises it there and says why.
   Records with an `available` or `partial` workaround list its `steps`,
   taken from their own errata sheet; where the sheet gives no action, the
   record carries the tag `no-steps-in-source` instead
   (`tests/core/test_workaround_steps.py`, all vendors). A record whose text
   says only some lot trace codes or date codes are affected fills
   `partially_affected_revisions` and `partially_affected_note`
   (`tests/core/test_lot_date_code_fields.py`; ST is left out, since there
   the fields follow the `/-` cells of Table 3).
   Random sample checks read records against their documents and keep the
   verdicts in `reports/sample-checks/` (see its README).
5. Data is licensed CC BY 4.0, except `data/espressif/` (CC BY-SA 4.0, like
   the Espressif documents it summarises); code is Apache-2.0. By contributing
   you agree to license your contribution under the matching license.

## Setup

```sh
uv sync
uv run mcu-errata-mcp-validate data tests/fixtures/data
uv run pytest
```

## Adding an erratum to an existing chip family

1. Open the vendor errata document and note its id, revision, date and URL.
2. Find the errata file for that document in `data/<vendor>/<family>/`
   (named `errata-<document-id>.yaml`), or create one:

   ```yaml
   schema_version: "0.2"
   kind: errata
   records:
     - id: <vendor>-<family>-<peripheral>-<short-slug>
       vendor: <vendor>
       family: <family>
       part_numbers: [<as written in the document>]
       affected_silicon_revisions: [<revision names from the revision map>]
       fixed_in_revision: <first fixed revision, or null>
       peripheral: <canonical name from schema/peripherals.yaml, e.g. adc>
       title: <one line, your own words>
       description_summary: >-
         <two to four sentences, your own words>
       trigger_conditions:
         - <condition>
       workaround:
         status: available   # available | partial | none
         summary: <one or two sentences>
         steps:
           - <step>
       detectability: static # static | revision_check | documentation_only
       source:
         document_id: <e.g. ES0182>
         document_revision: "<as printed>"
         date: YYYY-MM-DD   # as printed; YYYY-MM or null only if the document prints no day (schema 0.4)
         url: https://<vendor site>/<document>.pdf
         section: "<e.g. 2.1.8>"
   ```

3. Choose `detectability`:
   - `static`: a tool can see from source code or configuration that the code
     is exposed (a register setting, a peripheral mode, a clock choice);
   - `revision_check`: only the silicon revision decides, so the code has to
     read the revision at run time or the board's revision must be known;
   - `documentation_only`: neither; a developer has to read and judge.
4. The `id` is ours and must stay the same when the vendor renumbers sections.
   Use the vendor's own identifier, if the document has one, in `vendor_ref`.
   Optional fields, each only when the document says so: `impact`,
   `partially_affected_revisions` with `partially_affected_note` (only some
   batches affected), `workaround.handled_by` (software that already applies
   the workaround) and `source.archive_url`. See `schema/README.md`.
5. Run `uv run mcu-errata-mcp-validate data` and `uv run mcu-errata-mcp-report data`,
   and fix every reported problem.
6. In the pull request, list each record's id, title, detectability and source
   section, and list unverified records separately.

## Adding a new chip family

1. Create `data/<vendor>/<family>/` (lower case, e.g. `data/st/stm32f4/`).
2. Add a revision map, `revisions-<part-group>.yaml`, from the vendor document
   that lists the silicon revisions and the value software reads for each:

   ```yaml
   schema_version: "0.2"
   kind: revision_map
   vendor: <vendor>
   family: <family>
   part_numbers: [<parts sharing this revision scheme>]
   device_id: "<device id value, if the vendor has one>"
   id_source:
     location: <register or eFuse block>
     field: <bit field>
   revisions:
     - name: <revision name>
       id_value: "<value as printed, e.g. 0x1000>"
   source:
     document_id: <document>
     document_revision: "<as printed>"
     date: YYYY-MM-DD   # as printed; YYYY-MM or null only if the document prints no day (schema 0.4)
     url: https://…
     section: "<section or table>"
   ```

   One revision map per group of parts that shares a revision scheme. List
   `revisions` oldest to newest; the query layer treats the last one as the
   newest. If the
   document names a revision but gives no value, write `id_value: null` and list
   `revisions` in `unverified_fields`. When the document names a series whose
   name is the start of other series (`ESP32` and `ESP32-S2`), list the others
   in `excluded_part_prefixes`. When software reports the revision as M*100+X,
   set `id_encoding: major_minor_mxx` and write each `id_value` as `vM.X`.
3. Add errata files as described above. Every record must be covered by a
   revision map of the same vendor and family.
4. If the family needs a semi-automatic extractor, put it under
   `importers/<vendor>/`. Records are written by an agent from the source
   document, with every summary in its own words and every record citing its
   document, revision, date and section; values it cannot confirm go in
   `unverified_fields`. The validator and the tests check every record before
   it is committed.
5. Add a row for the group to its manufacturer's table in
   [docs/COVERAGE.md](docs/COVERAGE.md): the group's part numbers, the
   documents, their revisions and dates, and the record count, and update
   that manufacturer's totals at the top of the page.
   `tests/core/test_coverage_doc.py` checks both against the data. Keep
   counts out of README.md and other prose; they belong on that page.
6. Run the validator and the tests.

## Families with several revision maps and documents

These rules keep a new chip in a known family a data change, not a core change
(ROADMAP section 2).

- **One revision map per device id or errata sheet.** When parts share a
  part-number prefix but not a device id or an errata sheet (STM32F401xB/C at
  DEV_ID 0x423 and STM32F401xD/E at 0x433), give each its own
  `revisions-<part-group>.yaml` in the same `data/<vendor>/<family>/` folder,
  with `device_id` set. Write `part_numbers` so the groups do not overlap; the
  validator rejects overlapping patterns. A short name that matches both
  groups is answered with the choices and their device ids, and the device id
  itself (`0x433`) picks the group (P16).
- **One record per source document.** A record cites the one document it was
  read from. When two chips or revisions have their own documents for the same
  erratum (Nordic publishes one per chip and revision), each chip gets its own
  record with its own id, citation and `affected_silicon_revisions`. Reusing a
  summary written for another chip is fine once both pages have been read side
  by side; the record still cites its own chip's page. A sheet that covers
  several part groups (ES0182 for STM32F405/407 and F415/417) gives one record
  per erratum with every part group it names in `part_numbers`.
- **Document ids.** Use the id printed on the document as the vendor files it:
  `ES0182` for ST errata sheets (not the `DocIDxxxxxx` form), the errata
  document name for Nordic (`nRF52840-Rev3-Errata`), the esp-chip-errata
  series for Espressif. When the document also prints another id
  (an ST `DocIDxxxxxx`), list it in `source.document_aliases` so search finds
  the record by either (P17).
- **Revision encodings.** Pick the `id_encoding` from what software reads:
  `raw` for a register value (STM32 `DBGMCU_IDCODE.REV_ID`; several revisions
  may share one value, P13), `major_minor_mxx` for Espressif eFuse versions,
  `build_code_letter` for a Nordic build code (with `other_id_values` when one
  revision has several letters, P15; two revisions may share a letter, P19). A family that fits none of these needs a
  proposal in `SCHEMA_PROPOSALS.md` first.
- **Importers and freshness.** Tools that read a vendor's documents live in
  `importers/<vendor>/` with a README that lists every document, its version
  and date. A freshness check per vendor (`importers/st/`, `importers/ti/`,
  `importers/nordic/`, `importers/espressif/`) reports when a cited document
  has a newer version or lists errata the data does not have; all but Nordic
  run weekly.
- **Source hosts.** Every `source.url` and `source.archive_url` must be on a
  host the vendor publishes its documents on, as listed in `SOURCE_HOSTS` in
  `src/core/report.py` (for example `www.st.com` for ST). A new vendor, or a
  vendor that moves its documents, is added there in the same pull request;
  CI reports any other link as a problem.
- **Source manifest.** A pull request that cites a new document, or a new
  revision of one, updates `sources/<vendor>.yaml` in the same change: the
  document's revision, date and URL must match the records exactly (CI runs
  `importers/sources.py --check`). For a PDF, set `sha256` and
  `sha256_checked` back to `null` when the revision changes; the next run of
  the "Source files check" workflow prints the new SHA-256 to record.
- **Summary tables.** Every ST and TI record is compared on each pull request
  with the summary table of the PDF it cites (`importers/source_tables.py`):
  its section or advisory must have a row, its affected revisions must be the
  ones the row marks, and for ST its workaround status must match the row's
  letters (A available, P partial, N none). Where the document itself is
  unclear and the record says so in `unverified_fields`, a difference is a note.
  A new ST sheet revision needs its Table 3 columns added to `COLUMNS` in
  `importers/st/st_table.py`, read from the sheet's table header.

## Code changes

- Code, comments and commit messages are in English.
- `schema/` and the public interface in `src/core/__init__.py` are at schema
  v0.3 (v0.1 frozen in PR #1; v0.2 only adds optional fields; v0.3 adds
  reference-only records, see `schema/README.md`). Changing them
  needs explicit approval from the maintainers. Propose changes in
  `SCHEMA_PROPOSALS.md`.
- `src/query/`, `tests/query/`, `data/espressif/` and `importers/espressif/`
  belong to the query and ESP32 workstream; `src/core/`, `schema/`,
  `data/st/`, `importers/st/` and CI belong to the core and STM32 workstream.
- Add tests for new behaviour. Test data goes in `tests/fixtures/` and must be
  clearly fake.
- Work done by an AI agent says so: its commits end with a
  `Co-Authored-By: Claude <noreply@anthropic.com>` line. A maintainer merges.
- `main` is protected: every change comes through a pull request whose checks
  pass, and force-pushes and branch deletion are not allowed. Pull requests
  need no approving review.
