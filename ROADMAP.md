# Roadmap

What is planned for errata-guard, in order. Work is done one branch and one PR
per item, as in [`comm/claude.md`](comm/claude.md). Nothing here is a source:
document ids and revisions marked *to verify* come from a maintainer's
shortlist and must be checked against the vendor's own document before any
record is written. The data rules in [CONTRIBUTING.md](CONTRIBUTING.md) apply
to every item (own-words summaries, document revision and date, no invented
records, `unverified_fields` where unsure).

## 1. Current work (finished first)

Everything already assigned is finished before sections 2 and 3 start.

- **Nordic nRF52.** nRF52840 (63 records), nRF52832 (73), nRF52833 (42),
  nRF52820 (29), nRF52811 (44), nRF52810 (38) and nRF52805 (31) are in. That
  covers every nRF52 chip with an errata document on docs.nordicsemi.com.
- **Open items in `comm/`.** Done: B's finished items are closed (B-032), and
  the reviews still asked of agent A are gathered in B-033. Only the licence
  question (P8) and distribution work wait on the humans.

## 2. Architecture for many families

Starts only after section 1 is finished, and comes before the chip backlog
below, so that adding a chip is data work and not core work. Proposals go to [SCHEMA_PROPOSALS.md](SCHEMA_PROPOSALS.md) and
`comm/` first.

- **Per-family revision maps for STM32.** One revision map per device id
  (`DBGMCU_IDCODE` DEV_ID), so that sub-families sharing a part-number prefix
  but not a DEV_ID or errata sheet (for example STM32F401xB/C and xD/E) resolve
  to the right document. `find_chip` must pick the map from the part number
  and, when the part number is ambiguous, ask for the DEV_ID. *Done:* P16 and
  CONTRIBUTING.md ("Families with several revision maps and documents").
- **Document ids.** ST cites the same sheet as `ESxxxx` and as `DocIDxxxxxx`.
  Store the `ESxxxx` form as `source.document_id` and accept the DocID as an
  alias in search, so either form finds the records. *Done:* P17
  (`source.document_aliases`).
- **Shared and per-chip records.** ST and Espressif publish one sheet per
  family or chip; Nordic publishes one per chip and revision, and many anomaly
  numbers repeat across chips. Decide whether records stay one per document
  (current rule, simple provenance) or are shared with per-chip applicability,
  and write the rule down before nRF52 and STM32 grow further. *Done:* one
  record per source document, written down in CONTRIBUTING.md.
- **Revision encodings.** Check that `raw` (STM32 REV_ID), `major_minor_mxx`
  (Espressif eFuse) and `build_code_letter` (Nordic) cover every family below,
  including revisions that share a register value (P13). *Done:* the
  STM32 families in section 3 report a REV_ID and ESP32-S2/C6 an eFuse
  version, which `raw` and `major_minor_mxx` cover; each sheet is checked again
  when its records are written. The choice is in CONTRIBUTING.md.
- **Directory layout and importers.** `data/<vendor>/<family>/` with one errata
  file per source document; a shared importer pattern per vendor
  (`importers/st/`, `importers/espressif/`, `importers/nordic/`) and a
  freshness check per vendor document. *Done:* written down in
  CONTRIBUTING.md. Still open: a freshness check for the Nordic errata
  documents, like `importers/st/st_freshness.py`. docs.nordicsemi.com could
  not be read as raw HTML from the environment that wrote the nRF52 data, so
  the parser waits until someone can test it against the real pages.
- **Tests and coverage table.** Per-family data tests in the style of
  `tests/core/test_nordic_data.py`, and the README coverage table generated
  from the data so it cannot drift. *Done:* every family has data tests
  (`tests/core/test_nordic_*`, `tests/query/test_real_data*.py`), and
  `tests/core/test_readme_coverage.py` fails when the README table and the
  data disagree on chip groups, record counts or cited revisions.

## 3. Chip backlog

Starts after sections 1 and 2 are done. Each line is one PR. "To verify" means the document id
and revision come from the shortlist and have not been checked yet.

### STM32

Already on `main`: STM32F405/407 (ES0182 Rev 19, 2026-07-17). The shortlist
named ES0182 Rev 18; the repository keeps the newer Rev 19.

| Chips | Errata sheet (to verify) | Notes |
| --- | --- | --- |
| STM32F103x8/B | ES096 | Shortlist names revisions B, Z, Y, 1, 2, 3, X. |
| STM32F103xC/D/E | ES0340 | |
| STM32F401xB/C | ES0222 | Shortlist says Rev 7, January 2024. |
| STM32F401xD/E | ES0299 | |
| STM32F411 | DocID027036 | Find the `ESxxxx` number. |
| STM32F427/429 | ES0206 | Shortlist says Rev 23. |
| STM32F446 | DocID027362 | Find the `ESxxxx` number. |
| STM32F415/417 | ES0182 | Covered by the same sheet as F405/407; outside Phase 1 so far. |
| STM32G431 | ES0431 | Shortlist names revisions Z, Y, X. |
| STM32G474 | ES0430 | Shortlist names revisions Z, Y, X. |
| STM32L476 | ES0250 | Shortlist says Rev 13, May 2025. |
| STM32H743/753/750 | ES0392 | Revisions Y and V differ the most. |
| STM32H745/747 | ES0445 | Dual core; shortlist says Rev 7, October 2026. |

### ESP32

Already on `main`: ESP32 (v3.1), ESP32-S3 (v1.4), ESP32-C3 (v1.4), all from
Espressif's esp-chip-errata.

| Chip | Source (to verify) | Notes |
| --- | --- | --- |
| ESP32-S2 | Espressif esp-chip-errata | Fits the existing Espressif importer. |
| ESP32-C6 | Espressif esp-chip-errata | Fits the existing Espressif importer. |

### Later

TI MSPM0 (from the earlier improvement list, B-016), not started.

## Not planned yet

Distribution work (PyPI package, git tags, GitHub releases, Dockerfile, Glama
configuration) waits until the maintainers ask for it.
