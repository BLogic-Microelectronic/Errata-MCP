# Contributing to errata-guard

Thanks for helping. errata-guard is only useful if every record can be trusted,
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
   (for example `fixed_in_revision` when the document is unclear).
5. Data is licensed CC BY 4.0, code Apache-2.0. By contributing you agree to
   license your contribution under the matching license.

## Setup

```sh
uv sync
uv run errata-guard-validate data tests/fixtures/data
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
         date: YYYY-MM-DD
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
5. Run `uv run errata-guard-validate data` and `uv run errata-guard-report data`,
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
     date: YYYY-MM-DD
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
   `importers/<vendor>/`. Importers produce draft YAML; a person checks every
   record against the document before it is committed.
5. Run the validator and the tests.

## Code changes

- Code, comments and commit messages are in English.
- `schema/` and the public interface in `src/core/__init__.py` are at schema
  v0.2 (v0.1 frozen in PR #1; v0.2 only adds optional fields). Changing them
  needs explicit approval from the maintainers. Propose changes in
  `SCHEMA_PROPOSALS.md`.
- `src/query/`, `tests/query/`, `data/espressif/` and `importers/espressif/`
  belong to the query and ESP32 workstream; `src/core/`, `schema/`,
  `data/st/`, `importers/st/` and CI belong to the core and STM32 workstream.
- Add tests for new behaviour. Test data goes in `tests/fixtures/` and must be
  clearly fake.
