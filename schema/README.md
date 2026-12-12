# errata-guard schemas (v0.1)

JSON Schema (draft 2020-12) for the YAML files under `data/`. Status: **frozen**
as `schema/v0.1` (approved in PR #1). It changes only through a reviewed PR with
explicit approval from both maintainers.

Check data locally with `uv run errata-guard-validate data`; CI runs the same
check on every pull request.

| File | Validates |
| --- | --- |
| `common.schema.json` | Shared parts: vendor, family, part numbers, revision names, `source` |
| `errata.schema.json` | Files with `kind: errata`: a list of errata records |
| `revision_map.schema.json` | Files with `kind: revision_map`: revision names and readable ID values for one part group |

## Errata record

| Field | Required | Notes |
| --- | --- | --- |
| `id` | yes | `<vendor>-<family>-<peripheral>-<slug>`, lower case. Ours, stable when the vendor renumbers sections. |
| `vendor_ref` | no | The vendor's own erratum identifier, only if the document has one. |
| `vendor`, `family` | yes | Must match the directory `data/<vendor>/<family>/`. |
| `part_numbers` | yes | As written in the document. Lower-case `x` is a one-character wildcard (`STM32F407xx`). |
| `affected_silicon_revisions` | yes | Canonical revision names from the revision map (not aliases). |
| `fixed_in_revision` | yes | First fixed revision, or `null` if there is no fix. Must not also be affected. |
| `peripheral` | yes | Lower case; preferred names are listed in the schema. |
| `title` | yes | One line, own words, max 120 characters. |
| `description_summary` | yes | Own words, 2–4 sentences, max 800 characters. |
| `trigger_conditions` | yes | List; all must hold for the problem to appear. |
| `workaround` | yes | `status` (`available` / `partial` / `none`), `summary` (required unless `none`), optional `steps`. |
| `detectability` | yes | `static` (visible in code/config), `revision_check` (depends only on silicon revision), `documentation_only`. |
| `source` | yes | `document_id`, `document_revision`, `date` (YYYY-MM-DD), `url` (https), `section`; optional `title`, `page`. `section` is the locator printed in the document: a section number, or the erratum number when the document has no section numbers (e.g. web-first errata). |
| `unverified_fields` | no | Fields that could not be confirmed from the document. |
| `tags` | no | Free search keywords. |

## Revision map

One file per part group that shares a revision scheme (e.g. one STM32 DEV_ID).
Fields: `vendor`, `family`, `part_numbers`, optional `device_id`, `id_source`
(`location` + `field`, e.g. `DBGMCU_IDCODE` / `REV_ID`), `revisions` (each with
`name`, `id_value` — hex, decimal or `vX.Y` — optional `aliases` and `notes`),
`source`, optional `unverified_fields`. An `id_value` of `null` means the document
names the revision but gives no value; then `revisions` must be listed as unverified.

## Rules checked beyond the schema

The loader (`errata_guard.core.load_dataset`) and the validator also check:

- every data file sits at `<vendor>/<family>/<file>.yaml`;
- vendor/family in the file match its directory;
- record ids are unique and start with `<vendor>-<family>-`;
- every record is covered by exactly the revision maps of its vendor/family whose
  part numbers overlap, and names only revisions defined there;
- revision maps of one family do not claim the same parts;
- revision names, aliases and ID values are unique within a map.

## YAML notes

- Quote values that look like numbers but are text: `document_revision: "19"`,
  `section: "2.1"`. Dates may be written unquoted.
- Use the `.yaml` extension.
