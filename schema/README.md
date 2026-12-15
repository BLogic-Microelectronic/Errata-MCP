# mcu-errata-mcp schemas (v0.4)

JSON Schema (draft 2020-12) for the YAML files under `data/`. Version history:

- **v0.1**: frozen in PR #1 (tag `schema/v0.1`).
- **v0.2**: adds optional fields only, from `SCHEMA_PROPOSALS.md` P1.2–P7. A file
  that says `schema_version: "0.1"` is still valid and is read the same way.
- **v0.3**: adds reference-only records (`reference_only: true`, see below),
  chosen by the maintainers on 2026-12-13 for vendors whose document terms do
  not clearly allow our own summaries. Files that say `"0.1"` or `"0.2"` are
  still valid; a file with a reference-only record must say `"0.3"` or later.
- **v0.4**: a source `date` may be `YYYY-MM` when the document prints only a
  month and year, or `null` when it prints no date (the document is then known
  by its revision only), chosen by the maintainer on 2026-12-13 (P21). Nothing
  fills in a day or month the document does not print. Older files are still
  valid; a file with such a date must say `"0.4"`. Also in v0.4 (P22, chosen
  by the maintainer on 2026-12-14): a revision map may carry
  `id_value_source`, the document its `id_value` entries (and `device_id`)
  come from when that is not the document in `source`; a map with it must say
  `"0.4"`.

The schema changes only through a reviewed change with explicit approval from
the maintainers.

Check data locally with `uv run mcu-errata-mcp-validate data`; CI runs the same
check on every pull request.

| File | Validates |
| --- | --- |
| `common.schema.json` | Shared parts: vendor, family, part numbers, revision names, `source` |
| `errata.schema.json` | Files with `kind: errata`: a list of errata records |
| `revision_map.schema.json` | Files with `kind: revision_map`: revision names and readable ID values for one part group |
| `peripherals.yaml` | Canonical peripheral names and their synonyms (not a JSON Schema; checked by the validator) |

## Errata record

| Field | Required | Notes |
| --- | --- | --- |
| `id` | yes | `<vendor>-<family>-<peripheral>-<slug>`, lower case. Ours, stable when the vendor renumbers sections. |
| `vendor_ref` | no | The vendor's own erratum identifier, only if the document has one. |
| `vendor`, `family` | yes | Must match the directory `data/<vendor>/<family>/`. |
| `part_numbers` | yes | As written in the document. Lower-case `x` is a one-character wildcard (`STM32F407xx`). |
| `affected_silicon_revisions` | yes | Canonical revision names from the revision map (not aliases). |
| `fixed_in_revision` | yes | First fixed revision, or `null` if there is no fix. Must not also be affected. |
| `partially_affected_revisions` | no (v0.2) | Revisions the document says are affected only in some batches. Must also be in `affected_silicon_revisions`; needs `partially_affected_note`. |
| `partially_affected_note` | with the above | Own words: which batches, as the document says. |
| `peripheral` | yes | A canonical name from `peripherals.yaml`. A synonym (`twai`, `uart`, `rcc`, ...) is rejected with the canonical name to use. |
| `title` | yes | One line, own words, max 120 characters. |
| `description_summary` | yes | Own words, 2–4 sentences, max 800 characters. |
| `trigger_conditions` | yes | List; all must hold for the problem to appear. |
| `workaround` | yes | `status` (`available` / `partial` / `none`), `summary` (required unless `none`), optional `steps`, optional `handled_by` (v0.2): list of `{component, since?, note?}` naming software that already applies the workaround, only where the document says so. |
| `detectability` | yes | `static` (visible in code/config), `revision_check` (depends only on silicon revision), `documentation_only`. |
| `impact` | no (v0.2) | `data_corruption`, `hang_or_reset`, `functional`, `performance`, `security`, `cosmetic` or `hardware_damage` (only when the document says the chip can be permanently damaged). Only when the document states the effect. |
| `date_code` | no | Package date codes the erratum is limited to, only where the document gives them: `format` (`YWW`: last digit of the year and the week, as printed on ST packages), exactly one of `before` (affected below this code) and `through` (affected up to and including it), optional `from` (start of a closed range, needs `through`), optional `also` (single further codes), optional `note` (own words). Codes are digit strings. The tools tell the agent to ask for the date code on the package. |
| `source` | yes | `document_id`, `document_revision`, `date` (YYYY-MM-DD; v0.4: YYYY-MM for a month-only document, null for an undated one), `url` (https), `section`; optional `title`, `page`, `archive_url` (v0.2, https link that pins the exact text when the vendor page changes in place). Optional `document_aliases` (P17): other ids printed on the same document, such as an ST `DocIDxxxxxx` beside `ESxxxx`; search finds a record by any of them. `section` is the locator printed in the document: a section number, or the erratum number when the document has no section numbers (e.g. web-first errata). |
| `unverified_fields` | no | Fields that could not be confirmed from the document. v0.2 adds `partially_affected_revisions`, `impact`, `source.url` and `source.archive_url`. A field listed here must be present. |
| `tags` | no | Free search keywords. |

## Reference-only record (v0.3)

Some vendor documents are published under terms that do not clearly allow a
summary in our own words (for example CC BY-ND, or "reproduce only unmodified").
For those, a record can keep only facts and a link:

- `reference_only: true` and `vendor_ref` (required).
- `id`, `vendor`, `family`, `part_numbers`, `affected_silicon_revisions`,
  `fixed_in_revision`, `peripheral`, `source`, and optionally
  `unverified_fields` and `tags`, as for any record.
- No `title`, `description_summary`, `trigger_conditions`, `workaround`,
  `detectability`, `impact` or `partially_affected_*`: the schema rejects them.
  Copy no text from the document, not even its erratum titles.

The tools answer for such a record with fixed text of ours that names the
erratum id and says to read the source (`title` is "`<vendor_ref>`: reference
only, read the source document"), `workaround.status` `not_summarized`,
`detectability` `documentation_only`, `reference_only: true`, and a note. The
query layer ranks them with the errata that have no workaround.

## Revision map

One file per part group that shares a revision scheme (e.g. one STM32 DEV_ID).
Fields: `vendor`, `family`, `part_numbers`, optional `device_id`, `id_source`
(`location` + `field`, e.g. `DBGMCU_IDCODE` / `REV_ID`), `revisions` (each with
`name`, `id_value` — hex, decimal or `vX.Y` — optional `aliases` and `notes`),
`source`, optional `unverified_fields`. An `id_value` of `null` means the document
names the revision but gives no value; then `revisions` must be listed as unverified.
Two revisions may have the same raw `id_value` when the document gives them one
value; a tool given that value then names both (P13).
List `revisions` oldest to newest: the loader keeps file order, and the query
layer treats the last entry as the newest revision.

Added in v0.2 (all optional):

- `excluded_part_prefixes`: part numbers starting with one of these are not
  covered, though they match `part_numbers` (map `ESP32` excluding `ESP32-S2`).
  Each prefix must be matched by the map's part numbers and must not cover them.
- `id_encoding`: `raw` (default) or `major_minor_mxx`. With `major_minor_mxx` an
  integer M*100+X read from the chip means version `vM.X` (ESP-IDF: `301` =
  `v3.1`), every `id_value` must be a version, and integers below 100 are
  rejected as ambiguous.
- `id_encoding: build_code_letter` (P14): a revision is the hardware version
  letter of a build code, as Nordic names them (nRF52840 revision 3 is build
  code `Fx0`). Each `id_value` is that upper-case letter; a tool accepts the
  letter, a build code (`F00`), a marking line (`QIAA-F00`) or FICR
  `INFO.VARIANT` (`AAF0`, or the word `0x41414630`). Two revisions may share a
  letter (P19); a value with that letter then names both, and the tools ask for
  the revision name.
- A revision may be named `-` and have `id_value: "-"` (P20): NXP's LPC
  errata sheets mark a part's initial revision with a dash in the revision
  field of the package marking. Only the single dash is allowed.
- `other_id_values` on a revision (P15): more values that also mean that
  revision, written like `id_value` (nRF52810 revision 1 is build code `A`, `B`
  or `C` depending on the package). Requires a non-null `id_value`; the same
  format and uniqueness rules apply to each value.

## Peripheral vocabulary

`peripherals.yaml` maps each canonical name to its synonyms, for example
`can: [twai, bxcan, fdcan]` and `usart: [uart]`. Records store the canonical
name; queries accept either, so `get_errata(peripheral="twai")` and
`peripheral="can"` give the same answer. Add a new name in the same change as
the first record that needs it.

## Part-number matching

A query can match several chip groups (`ESP32-S3-WROOM-1` matches both `ESP32`
and `ESP32-S3`). The group whose pattern matches the most fixed characters wins;
only a tie is reported as ambiguous. Revision maps of one family that overlap
must separate their parts with `excluded_part_prefixes`.

## Rules checked beyond the schema

The loader (`mcu_errata_mcp.core.load_dataset`) and the validator also check:

- every data file sits at `<vendor>/<family>/<file>.yaml`;
- vendor/family in the file match its directory;
- record ids are unique and start with `<vendor>-<family>-`;
- every record is covered by exactly the revision maps of its vendor/family whose
  part numbers overlap, and names only revisions defined there;
- revision maps of one family do not claim the same parts (after exclusions);
- revision names and aliases are unique within a map, and so are ID values
  with `id_encoding: major_minor_mxx` (a raw register value may be shared:
  ES0182 gives revisions Y and 4 one REV_ID; so may a build-code letter, P19:
  nRF9160 revisions 1 and 2 are build codes B0A and B1A); no revision lists
  the same value twice;
- `peripheral` is a canonical name from `peripherals.yaml`;
- `partially_affected_revisions` is a subset of `affected_silicon_revisions`;
- `excluded_part_prefixes` match the map's parts without covering them;
- with `id_encoding: major_minor_mxx`, every `id_value` is a version; with
  `build_code_letter`, one upper-case letter;
- `peripherals.yaml` itself: valid names, no synonym used twice or as a key.

## YAML notes

- Quote values that look like numbers but are text: `document_revision: "19"`,
  `section: "2.1"`. Dates may be written unquoted.
- Use the `.yaml` extension.
