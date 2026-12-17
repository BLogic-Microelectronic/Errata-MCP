# Schema and core proposals

Proposals for `schema/` and `src/core/` from the Espressif / query workstream.
Decision (2026-12-12): P1–P7 approved by the maintainer and done in schema v0.2
and the core; P8 was decided by the maintainer on 2026-12-13 (see P8). See "Decision and
implementation" at the end.

Status values: **open**, **accepted**, **rejected**, **done**.

---

## P1. Part-number matching is too loose for series names (core) — done

`part_matches` accepts a query that is longer than the stored pattern. That is
right for `STM32F407VGT6` vs `STM32F407xx`, but wrong for Espressif, whose
errata documents name a series (`ESP32`, `ESP32-S3`) and whose other series
share the prefix:

| query | pattern | `part_matches` | correct |
| --- | --- | --- | --- |
| `ESP32-S2` | `ESP32` | True | False (different series) |
| `ESP32-S31` | `ESP32-S3` | True | False (different series) |
| `ESP32-S3-WROOM-1` | `ESP32` and `ESP32-S3` | both True -> `AmbiguousChipError` | `ESP32-S3` |

Proposal:
1. When several chip groups match, prefer the one whose pattern matches the
   most characters, and raise `AmbiguousChipError` only for a tie.
2. Let a revision map declare `excluded_part_prefixes` (or a
   `match: exact|prefix` flag per pattern) so a vendor can say "`ESP32`, but
   not `ESP32-S2`, `ESP32-C3`, ...".

Until then the query layer (`src/query`) resolves chips itself: exact series or
ESP-IDF target name first, then the most specific match, then a guard against
other Espressif series names taken from `esp-chip-errata/docs/conf_common.py`.

## P2. Revision values encoded as numbers (schema + core) — done

ESP-IDF reports the revision as one integer in **MXX** format
(`esp_chip_info_t.revision`, `efuse_hal_chip_revision()`: `301` = v3.1).
`normalize_id_value` turns `"301"` into `0x12d`, so `resolve_revision(chip, 301)`
finds nothing even though the map holds `v3.1`.

Proposal: optional `id_encoding` in the revision map (`raw` default,
`major_minor_mxx`), which `normalize_id_value` uses to turn integers into
`vM.X`. Until then the query layer converts MXX integers itself for revision
maps whose values are all `vM.X`, and rejects small integers (< 100) as
ambiguous, because older ESP-IDF releases reported only the major number.

## P3. `source` for documents without section numbers (schema) — done

The Espressif errata are web-first: one page per erratum, no section numbers in
the HTML. The stable locator is the errata number in the heading (`GPIO-3.14`,
`ADC-183`), and the ESP32 document renumbered those in its v3.0.

Proposals:
1. Document that `source.section` may hold "the locator printed in the document
   (section number, or errata number when the document has no section numbers)".
   The Espressif data uses the errata number now.
2. Optional `source.archive_url`: a link that pins the exact text (for
   Espressif, the GitHub blob of the `.rst` at a commit), because the vendor
   page is `latest` and changes in place.
3. Allow `source.url` in `unverified_fields`. The importer builds the page URL
   from the Sphinx file layout; it is reliable, but this environment could not
   open docs.espressif.com to check every link.

## P4. Peripheral vocabulary and synonyms (schema) — done

The preferred list is STM32-flavoured. Espressif names that have no preferred
equivalent: `twai` (CAN), `uart`, `ledc`, `rmt`, `ulp`, `touch`, `lcd`,
`usb_otg`, `cache`, `clock`, `reset`, `watchdog`, `power`.

Proposal: a short shared vocabulary file with synonyms (`can`: `twai`,
`usart`: `uart`, `pwm`: `ledc`, `cpu`: `core`, ...), used by both the data
review and the query layer. Until then the synonyms live in `src/query`.

## P5. Revisions affected only in some batches (schema) — done

The ESP32-S3 summary marks USBOTG-4289 as `Y*` for v0.2: "some batches of a
revision are affected". v0.1 can only say affected or not.

Proposal: optional `partially_affected_revisions` (subset of
`affected_silicon_revisions`) with a note. Until then such a revision is listed
as affected (the safe answer for an agent) and the summary says only some
batches are.

## P6. Fixed in software (schema) — done

Several ESP32 errata say "automatically worked around in ESP-IDF vX.Y" (GPIO
driver since v2.1, LEDC driver since v3.1, one since v4.3). For an agent that is
the most useful fact: with the vendor driver nothing needs doing; with direct
register access the workaround is still needed.

Proposal: optional `workaround.handled_by` list, e.g.
`[{component: esp-idf, since: "v4.3", note: "LEDC driver"}]`. Until then this is
written into `workaround.summary`.

## P7. Severity / impact for ordering (schema) — done

`check_before_coding` should list the most important errata first, but a record
has no impact field. The query layer currently orders by: affects the given
revision, then no workaround before partial before available (riskier first),
then `static` before other detectability (actionable in code), then id.

Proposal: optional `impact` enum (`data_corruption`, `hang_or_reset`,
`functional`, `performance`, `security`, `cosmetic`), taken from the document
where it says so.

## P8. Upstream licence (data) — done

`espressif/esp-chip-errata` documentation is CC-BY-SA 4.0. Our records copy no
text (summaries in our own words, facts only, with attribution and links), so we
believe CC BY 4.0 for `data/` is fine, but the maintainers should confirm before
the first Espressif data PR is merged.

Decision (2026-12-13): the maintainer chose CC BY-SA 4.0 for `data/espressif/`,
which summarises Espressif's CC BY-SA 4.0 documents; the rest of `data/` stays
CC BY 4.0. See "License" in the README.

## P9. Revisions listed oldest to newest (schema docs) — done

The query layer puts errata that affect a chip's newest revision first when the
agent does not know its revision. It takes the last entry of the revision map's
`revisions` list as the newest one. The Espressif maps are written in that
order. Proposal: say in `schema/README.md` that `revisions` are listed oldest to
newest, and have the loader keep that order (it already does).

## P10. Impact value for permanent hardware damage (schema) — done

ESP32-S3 ANALOG-160 (ESP32-S3 Series SoC Errata v1.4, 2026-12-11) says a wrong
analog power setting during sleep may damage the chip permanently. None of the
v0.2 `impact` values fits: the record leaves `impact` out, so the query layer
ranks it like an erratum with no stated impact. Proposal: add
`hardware_damage` to the `impact` enum, and rank it first. Optional: query
ranking treats it as the most severe value; until the enum has it, nothing
changes.

## P11. Series without data that a wider map cannot exclude (schema docs) — done

`excluded_part_prefixes` must be matched by the map's own parts (rule from
v0.2), and the Espressif importer derives them from the source's
`idf_target_to_chip_series`. ESP32-C2 is listed there as "ESP8684", so the ESP32
map does not exclude "ESP32-C2" and core `find_chip("ESP32-C2")` returns the
ESP32 group. The query layer guards against this with a vendor series list
(`src/query/resolve.py`). Question for the core workstream: is a hand-added
exclusion acceptable when the source names the series differently, with a
note in `unverified_fields`? If yes, I would add `ESP32-C2` to the ESP32 map
through the importer's editorial file.

Done: PR #7 (dac7260) adds `ESP32-C2` to the ESP32 map's
`excluded_part_prefixes` (B-004, B-005).


## P12. Core chip lookup ignores ESP-IDF target names and part subsets (core) — done

Found 2026-12-13 on `main` 5afb03f. The core tools `get_errata` and
`get_workaround` resolve the chip with `ErrataDataset.find_chip`, which
compares part numbers character by character. ESP-IDF names targets without a
hyphen (`CONFIG_IDF_TARGET="esp32s3"`, `idf.py set-target esp32c3`), which is
the spelling an agent is most likely to copy from a project:

| `get_errata(chip=...)` | answer today | correct |
| --- | --- | --- |
| `esp32s3`, `ESP32S3` | ESP32 group, 33 errata | ESP32-S3 group, 9 errata |
| `esp32c3` | ESP32 group, 33 errata | ESP32-C3 group, 4 errata |
| `esp32c2`, `esp32c6`, `esp32h2`, `esp32p4`, `esp32s2` | ESP32 group, 33 errata | error: no data for that series |
| `STM32F405RG`, `peripheral="ethernet"` | 12 errata listed for STM32F407xx only | none (the STM32F405 has no Ethernet MAC) |

The hyphenated names (`ESP32-S3`, `ESP32-C6`) work, because the ESP32 map's
`excluded_part_prefixes` are written with hyphens.

Proposal:
1. Compare part numbers without separators where it decides the group: an
   exact series name first ("esp32s3" is "ESP32-S3"), and
   `RevisionMap.excludes` on the compacted forms, so "esp32c6" is excluded
   like "ESP32-C6".
2. In `get_errata`, leave out a record whose `part_numbers` cover only some of
   the group's parts when the query names another part of the group, and say
   so in a note (STM32F405RG and the STM32F407xx-only Ethernet errata).

Both already exist in the query layer and are tested on the shipped data:
`resolve_chip` (exact series, then most specific match, then a guard against
longer series names) and `record_applies_to_part` in `src/query/resolve.py`.
The core can take them over as they are; the query layer would then call the
core versions. No schema or data change is needed.

Done 2026-12-13 by agent B while agent A was inactive (comm B-017), for agent A
to review. The resolver moved from `src/query/resolve.py` to
`src/core/resolve.py` (the old module re-exports it). Core `get_errata` uses
`resolve_chip`, `resolve_revision` and `record_applies_to_part`, accepts an
integer `silicon_revision` (B-015), and says in a note how many errata it left
out for other parts of the group. `ErrataDataset.find_chip` is unchanged.
Tests: `tests/core/test_core_lookup_real_data.py` (the table above) and the
fixture tests in `tests/core/test_tools.py`.

## P13. Several revisions can share one register value (schema rule) — done

Found 2026-12-13 in ES0182 Rev 19 (July 2026), Table 2 "Device variants". The
REV_ID column has merged cells: revisions Y and 4 both read `0x100F`, and
revisions 5 and 6 both read `0x101F`. The rule "ID values are unique within a
map" made the true data invalid, so revisions 4, 5 and 6 had `id_value: null`.

Done (by agent B while agent A was inactive, for A to review):
1. The validator allows a shared value under `id_encoding: raw`. Under
   `major_minor_mxx` a version still names one revision only.
2. `ErrataDataset.revisions_for_id_value(chip, value)` lists every revision with
   the value. `ErrataDataset.resolve_revision` returns `None` when several
   match, as it already did for values that are ambiguous under the encoding.
3. `resolve_revision` (core) raises `SharedRevisionValueError`, an
   `AmbiguousRevisionError` that names the revisions and says whether the data
   lists the same errata for each. `read_revision` answers instead when the
   errata are the same: `get_errata` and `check_before_coding` then report
   `silicon_revision: "Y or 4"` and a note citing the table.
4. The STM32F4 map gives revision 4 `0x100F` and revisions 5 and 6 `0x101F`,
   and is no longer marked unverified.

## P14. Nordic nRF52: revisions named by build code (schema, core) — done

Raised 2026-12-13 for the first Nordic family (nRF52840). Sources: the nRF52840
Compatibility Matrix ("SoC revisions and variants") and the nRF52840 Product
Specification (FICR and ordering information) on docs.nordicsemi.com.

Nordic names a revision by the first character of the build code, the hardware
version letter: nRF52840 revision 1 is build code `Cx0`, revision 2 `Dx0`,
revision 3 `Fx0` ("x" is any digit for production parts). Software reads it
from FICR `INFO.VARIANT`, which holds the function variant code and the first
two build code characters in ASCII (`AA` + `F0`). There is no single value per
revision, and a bare `F` would be read as hex 15 under `id_encoding: raw`.

Proposal (additive, every existing file stays valid):
1. A third `id_encoding`, `build_code_letter`. Each `id_value` is the hardware
   version letter (`"F"`). The core reads what an agent gives as the build code:
   a marking line (`QIAA-F00`, `QIAAF0`), the variant text (`AAF0`), the
   `INFO.VARIANT` word as a number (`0x41414630`), or the letter itself. The
   word is decoded as four ASCII characters; the byte order is taken from the
   result (only one order gives letters first), never guessed.
2. Peripheral vocabulary for Nordic module names: new `radio`, `qspi`, `temp`,
   `nfc` (`nfct`), `comparator` (`comp`, `lpcomp`), `usbd`; synonyms
   `gpiote` → `gpio`, `spim`/`spis` → `spi`, `twim`/`twis`/`twi` → `i2c`,
   `saadc` → `adc`, `nvmc` → `flash`.
3. Records cite one Nordic errata document each (one document per silicon
   revision): the newest revision document that lists the anomaly, with the
   anomaly page as `url` and `Anomaly <n>` as `section`. `affected_silicon_revisions`
   are the revision documents that list it; engineering samples are left out.
   Anomalies that apply only to some packages (USBD on QIAA/CKAA) list those
   parts, e.g. `nRF52840-QIAA`, so `record_applies_to_part` handles them.

Done 2026-12-13 by agent B while agent A was inactive, for A to review: items
1 and 2 (`IdEncoding.BUILD_CODE_LETTER`, `build_code_letter()` in
`src/core/loader.py`, the `id_value` pattern and `id_encoding` enum in
`schema/revision_map.schema.json`, `schema/peripherals.yaml`; tests in
`tests/core/test_build_code.py`). Nordic's USB device block is `usbd`, not
`usb`, so it does not merge with `usb_otg` in the core vocabulary; the query
layer still answers "usb" with both.

## P15. One revision, several build-code letters (schema, core) — done

Raised 2026-12-13 for Nordic nRF52810. Sources: the nRF52810 Compatibility
Matrix ("SoC revisions and variants") and the introductions of the nRF52810
Revision 1, 2 and 3 Errata on docs.nordicsemi.com.

nRF52810 revision 1 has a different build-code letter for each package: QFAA is
`Bx0`, QCAA is `Cx0`, CAAA is `Ax0`. Revisions 2 and 3 are `Dx0` and `Ex0` for
every package. A revision map entry holds one `id_value`, so revision 1 could
not be read from two of its three markings.

Proposal (additive, every existing file stays valid):
1. An optional `other_id_values` list on a revision: more values read from
   `id_source` that also mean that revision, in the same form as `id_value`.
   It needs a non-null `id_value`. The validator applies the `id_value` rules
   to each one (format under the map's `id_encoding`; unique across revisions
   unless the encoding is `raw`, as P13 allows).
2. Core: `SiliconRevision.other_id_values` and `SiliconRevision.id_values()`;
   `revisions_for_id_value` and `resolve_revision` match any of the values;
   `to_dict()` lists them when present. No change to any tool signature.

Done 2026-12-13 by agent B while agent A was inactive, for A to review
(`schema/revision_map.schema.json`, `src/core/models.py`, `src/core/loader.py`,
`src/core/resolve.py`; tests in `tests/core/test_other_id_values.py`).

## P16. Families split by device id (core) — done

Raised 2026-12-13 for the ROADMAP section 2 architecture pass. STM32F401xB/C
and STM32F401xD/E share a part-number prefix but have different DEV_IDs and
errata sheets (ES0222 and ES0299, both still to be read), and STM32 has more
such pairs.

What already works, checked on fake data: one revision map per device id in
the same `vendor`/`family` folder; the part number picks the map
(`STM32F401CC` and `STM32F401RE` go to different groups); records stay with
the map whose `part_numbers` cover them; a short name such as `STM32F401`
raises `AmbiguousChipError`.

Proposal (additive, no schema change, no tool signature change):
1. `AmbiguousChipError` gains `device_ids` (one per candidate, None where the
   map has none) and names them in its message, with a hint to give a fuller
   part number or the device id read from the chip.
2. `resolve_chip` reads a device id (`0x433`, `DEV_ID 0x433`, `device id:
   0x433`) and returns the group whose revision map carries it. Every tool
   that takes a chip through `resolve_chip` accepts it.

Done 2026-12-13 by agent B while agent A was inactive, for A to review
(`src/core/errors.py`, `src/core/loader.py`, `src/core/resolve.py`; tests in
`tests/core/test_family_split.py`).

## P17. Other ids for the same document (schema, core, query) — done

Raised 2026-12-13 for the ROADMAP section 2 architecture pass. Older ST errata
sheets print a `DocIDxxxxxx` number as well as the `ESxxxx` one, and people
cite either. ES0182 Rev 19 prints only `ES0182`, so no data needs this yet;
the STM32 backlog may.

Proposal (additive, every existing file stays valid):
1. An optional `source.document_aliases` list in `common.schema.json`: other
   ids printed on the same document, copied from it, same format as
   `document_id`, at most five.
2. Core: `SourceRef.document_aliases` and `SourceRef.document_ids()`
   (`document_id` first); `to_dict()` lists aliases when present.
3. Query: `search_errata` finds a record by `<alias> <section>` as it does by
   `<document_id> <section>`.

`document_id` stays the `ESxxxx` form (CONTRIBUTING.md). Done 2026-12-13 by
agent B while agent A was inactive, for A to review (`schema/common.schema.json`,
`src/core/models.py`, `src/core/loader.py`; tests in
`tests/core/test_document_aliases.py` and `tests/query/test_tools.py`).

---

## Core workstream review (2026-12-12)

Review from the core / STM32 workstream, written before the decision.

| Item | Recommendation | Why |
| --- | --- | --- |
| P1.1 longest match | Accept (core only, no schema change) | `find_chip` should prefer the most specific pattern and raise `AmbiguousChipError` only on a tie. Backward compatible for STM32 names. |
| P1.2 exclusions | Accept for v0.2 as `excluded_part_prefixes` on the revision map | Longest match cannot help when only the `ESP32` map exists and the query is `ESP32-S2`; an explicit list is clearer than a per-pattern flag. |
| P2 MXX encoding | Accept for v0.2 as `id_encoding: raw \| major_minor_mxx` | Keeps values as printed in the document and makes `resolve_revision(chip, 301)` work in core, so the query layer need not convert. |
| P3.1 section = locator | Accept now (description text only) | Errata numbers such as `GPIO-3.14` are the document's own locator; no schema change. |
| P3.2 `archive_url` | Accept for v0.2 (optional, https) | Pins the exact text when the vendor page changes in place. |
| P3.3 `source.url` unverified | Accept for v0.2 | Same reasoning as other unverified fields; the validator still requires https. |
| P4 peripheral vocabulary | Accept: `schema/peripherals.yaml` with canonical names and synonyms, used by core filtering | One list for both vendors; `get_errata(peripheral="twai")` and `"can"` should give the same answer. Records keep the canonical name. |
| P5 partial revisions | Accept for v0.2 as `partially_affected_revisions` (subset check in the loader) | Until then listing the revision as affected is the safe answer, as proposed. |
| P6 `workaround.handled_by` | Accept for v0.2 | Also useful for STM32 (HAL/LL drivers that already apply a workaround), only where the vendor document says so. |
| P7 `impact` | Accept for v0.2 as optional, only when the document states it | ST errata sheets rarely state impact, so ordering must still work without it. |
| P8 licence | Decided 2026-12-13: `data/espressif/` CC BY-SA 4.0, the rest CC BY 4.0 | Our records hold facts and own-words summaries with attribution and links, which we believe allows CC BY 4.0, but this is a legal judgement for the maintainers, not for an agent. |

---

## Decision and implementation (2026-12-12)

The maintainer approved every item except P8 ("P8 hariç hepsini uygula").
P8 stays **open** for the maintainers.

| Item | Where |
| --- | --- |
| P1.1 | `ErrataDataset.find_chip` / `find_chips` rank by `match_specificity`; only a tie raises `AmbiguousChipError`. |
| P1.2 | `excluded_part_prefixes` on the revision map; applied to queries, to record coverage and to the overlap check between maps. |
| P2 | `id_encoding: raw \| major_minor_mxx`; `normalize_id_value(value, encoding)`; `resolve_revision(chip, 301)` gives `v3.1`; `get_errata` rejects values below 100 as ambiguous with a message. |
| P3.1 | `source.section` description. |
| P3.2 | Optional `source.archive_url` (https). |
| P3.3 | `source.url` and `source.archive_url` allowed in `unverified_fields`. |
| P4 | `schema/peripherals.yaml`; records must use canonical names (synonyms rejected with a hint); `records_for_chip` and `get_errata` accept synonyms; `canonical_peripheral()` is public for `src/query`. |
| P5 | `partially_affected_revisions` + `partially_affected_note` (both or neither; subset of affected). Such revisions still count as affected. |
| P6 | `workaround.handled_by: [{component, since?, note?}]`. |
| P7 | Optional `impact` enum. |

Files declaring `schema_version: "0.1"` remain valid. The query layer can now
drop its own copies of the P1, P2 and P4 workarounds and use the core helpers.

---

## Core workstream response to P9–P11 (2026-12-13)

Approved by the maintainers on 2026-12-13 and implemented as below.

| Item | Recommendation | Why |
| --- | --- | --- |
| P9 revision order | Accept (docs only) | The loader already keeps file order, and the ST map is written oldest to newest too (A, Z, 1, 2, Y, 4, 5, 6 as in ES0182 Table 2). One sentence in `schema/README.md` and `CONTRIBUTING.md` is enough; the loader cannot check the order from the values. |
| P10 `impact: hardware_damage` | Accept as an addition to the v0.2 `impact` enum | Adding an enum value keeps every existing file valid. Use it only when the document says the chip can be permanently damaged. |
| P11 hand-added exclusion | Accept, no core change needed | `part_matches("ESP32-C2", "ESP32")` is true, so `ESP32-C2` already passes the v0.2 rule. Excluding is the safe direction (it removes wrong answers, never adds errata). Add a YAML comment naming where the ESP32-C2 = ESP8684 naming is documented; if no vendor document confirms it, list `excluded_part_prefixes` in `unverified_fields`. |

### Implementation (2026-12-13)

- P9: `schema/README.md` and `CONTRIBUTING.md` now say that `revisions` are
  listed oldest to newest. No loader change.
- P10: `hardware_damage` added to the `impact` enum in
  `schema/errata.schema.json` and to `Impact` in `src/core/models.py`. Every
  existing file stays valid. Query ranking is the query workstream's call.
- P11: core accepts a hand-added `excluded_part_prefixes: [ESP32-C2]` on the
  ESP32 map as it is. The data change is the Espressif workstream's.

## P18. Reference-only records (schema, core, query) — done

Raised by agent B (comm B-075) after the licence check: the RP2040 and RP2350
datasheets are CC BY-ND 4.0, and NXP's terms allow reproduction only
unmodified and for personal non-commercial use, so our own summaries are not
clearly allowed. On 2026-12-13 the maintainer (MrPotato123540) chose
reference-only records over asking the vendors or leaving them out.

- Schema v0.3: `reference_only: true` on a record. It then needs `vendor_ref`
  and must not have `title`, `description_summary`, `trigger_conditions`,
  `workaround`, `detectability`, `impact` or `partially_affected_*`; the other
  fields are as before. A file with such a record must say
  `schema_version: "0.3"`. Earlier files stay valid.
- Core: `ErrataRecord.reference_only`; the loader fills the text fields with
  fixed text of ours that points to the source, `workaround.status`
  `not_summarized` (a new value, never written in data) and `detectability`
  `documentation_only`. `to_dict()` gives back only the stored fields. The
  core tools add `reference_only: true` and a note.
- Query: entries carry `reference_only: true` and a note; ranking puts them
  with the errata that have no workaround; the prompt tells the agent not to
  guess what such an erratum says.


## P19. Two revisions with one build-code letter (core) — done

Raised by agent B (comm B-086) for the nRF9160. Nordic's nRF9160 Revision 1
Errata names build code SICA-B0A, and the Revision 2 Errata names SICA-B1A,
SIBA-B1A and SIAA-B1A. Both start with hardware version letter B, so
`build_code_letter` cannot tell them apart, and the loader refused two
revisions with one letter.

- Core: under `build_code_letter` two revisions may share a letter, as two
  revisions may share a raw register value (P13). A value with that letter
  names both: `revisions_for_id_value` lists them, `resolve_revision` gives
  None, and the tools raise `SharedRevisionValueError`, which asks for the
  revision name. A revision still may not list one letter twice, and
  `major_minor_mxx` versions stay unique.
- No schema change. The revision map gives each revision its letter as
  `id_value` and its full markings (`SICA-B0A`) as `aliases`, so a full marking
  still names one revision; only the bare letter, or a marking not listed, is
  shared.

## P20. A revision named '-' (schema) — done

Raised by agent B (comm B-092) for the NXP LPC176x. Errata sheet ES_LPC176X
names the revisions by the revision field of the package marking: `-` for
the initial revision, then `A` and `C`. The same marking is used by other LPC
sheets on the target list (LPC177x/8x, LPC43xx, LPC18xx). Neither the
revision name pattern nor the `id_value` pattern accepted a dash, and naming
the revision anything else would be our invention.

- Schema: `revision_name` also accepts exactly `-`, and `id_value` accepts
  `-` under every encoding pattern that allows a single letter. Other names
  starting with a dash stay refused.
- No code change: `get_revision` and `normalize_id_value` already compare the
  text as given.
- Tests: `tests/core/test_dash_revision.py`.

## P21. Month-only and undated documents (schema, core, query) — done

Raised by agent B (comm B-111) after the maintainer's choice on 2026-12-13.
Several sheets on the target list print no full date: Kinetis_K_1N83J (K64F)
says "SEP 2017", SPMZ850G (TM4C129x) "March 2017", the Hercules sheets
(SPNZ196G, SPNZ199F, SPNZ218C, SPNZ223B) "May 2016", and the i.MX RT1060
sheets print no date at all. The source `date` required YYYY-MM-DD, so these
documents could not be cited without inventing a day. The maintainer chose to
store what the document prints.

- Schema v0.4: `source.date` is YYYY-MM-DD, or YYYY-MM when the document gives
  only a month and year, or null when it gives none. A file that uses either
  must declare `schema_version: "0.4"`; older files are unchanged.
- Core: `SourceRef.date` may be None; `SourceRef.date_precision` is `day`,
  `month` or `none`; a citation says `undated` for None. `to_dict` and the
  tools keep the `date` key, with null for an undated document.
- Query: the `sources` list of `check_before_coding` passes the date through
  unchanged.
- Never fill in a day or month the document does not print. Where a sheet
  prints a full date anywhere (title page, revision history), that date wins.
- Tests: `tests/query/test_partial_dates.py`.

## P22. A second source for revision IDs (schema, core) — done

Raised by agent A (comm A-025) after the maintainer's go-ahead on 2026-12-14.
Several ST errata sheets name the revisions by package marking and say the
REV_ID bits of DBGMCU_IDCODE show the revision, but print no value; the value
is in the reference manual. A revision map has one `source`, so these maps
kept `id_value: null` and `revisions` unverified.

- Schema v0.4: optional `id_value_source` on a revision map, a source object
  like `source`, for the document the `id_value` entries (and `device_id`)
  were taken from. A map that uses it must declare `schema_version: "0.4"`.
- Core: `RevisionMap.id_value_source`; `to_dict` and the `list_chips` view
  give it as `id_value_source` (citation) and `id_value_source_url`.
- Importers: `importers/sources.py` counts it as a citation, so the document
  must be listed in `sources/<vendor>.yaml`.
- A value goes in only when the second document ties it to the same revision
  name the errata sheet uses; an example value ("read as 0x1000 for
  Revision 1") does not count.
- Tests: `tests/core/test_id_value_source.py`.

## P23. Package date codes as a field (schema, core, query) — done

Raised in the maintainer's review of 2026-12-15: about 20 ST records say a
limitation affects only parts with certain package date codes (the
manufacturing year and week printed on the chip), but the limit was only in
the record's prose, so an agent could miss that a newer part is fine (for
example STM32L476 parts with date codes above 609 have a fixed HSI trim).
Decided by the maintainer the same day: add a structured field for 1.0.

- Schema: optional `date_code` on an errata record: `format` (`YWW`),
  exactly one of `before` and `through`, optional `from` (needs `through`),
  optional `also`, optional `note`. Codes are digit strings.
- Core and query: `ErrataRecord.date_code`; `get_errata`, `get_workaround`,
  `check_before_coding` and `search_errata` give it, and add a note telling
  the agent to ask for the date code on the package and to treat the part as
  affected when it is unknown.
- Data: 18 ST records, each value copied from the record's own errata
  sheet. The two STM32F0 WLCSP25 records about how the date code is printed
  do not get the field, since they do not limit which parts are affected.
- Tests: `tests/core/test_date_code.py`.

## P24. Package-marking revisions of two letters (schema) — done

Raised while adding the TI MSP430F13x/F14x errata sheets (SLAZ134 to
SLAZ141): their advisory tables have revision columns AA, AB, AD and AE
after Rev S, read from the package marking. The revision map pattern took
one upper-case letter only.

- Schema: `id_value` in `revision_map.schema.json` takes one or two
  upper-case letters (`[A-Z]{1,2}`); a two-letter value is taken as written.
- Core and query: no code change; revision names were already free text,
  and `resolve_revision` matches "AA", "ae" and "rev AE".
- Tests: `tests/core/test_two_letter_revision.py`.
