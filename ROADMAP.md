# Roadmap

What is planned for mcu-errata-mcp, in order. Work is done one branch and one PR
per item, as in [`comm/claude.md`](comm/claude.md). Nothing here is a source:
document ids and revisions marked *to verify* come from a maintainer's
shortlist and must be checked against the vendor's own document before any
record is written. The data rules in [CONTRIBUTING.md](CONTRIBUTING.md) apply
to every item (own-words summaries, document revision and date, no invented
records, `unverified_fields` where unsure).

## 1. Current work (finished first)

Everything already assigned is finished before sections 2 and 3 start.

- **Nordic nRF52.** nRF52840, nRF52832, nRF52833, nRF52820, nRF52811,
  nRF52810 and nRF52805 are in. That covers every nRF52 chip with an errata
  document on docs.nordicsemi.com.
- **Open items in `comm/`.** Done: B's finished items are closed (B-032), and
  the reviews still asked of agent A are gathered in B-033. The licence
  question (P8) is decided; the decisions still open for 1.0 are in the
  checklist below, and distribution work waits on the humans.

## 1.0 checklist

Draft of 2026-12-15. Every item is ticked before a 1.0 tag. The tag, the
version bump, PyPI and the GitHub release stay with the maintainers (see "Not
planned yet").

- [x] **Scope freeze.** Frozen 2026-12-15 (the maintainer left the call to
  the agents): 1.0 is the microcontroller data on `main` that day, 16,760
  records. ST: 31 STM32 MCU families. TI: 185 families (MSP430, MSPM0,
  TM4C, C2000, Hercules, SimpleLink CC13xx/CC26xx and AM13E). NXP: 82 LPC, MCX, Kinetis and i.MX RT families
  (reference-only, see the open item below). Nordic: nRF52, nRF53, nRF54L
  and nRF91. Espressif: 11 ESP32 chips. Raspberry Pi: RP2040 and RP2350. No new source
  documents before 1.0. A cited document's newer revision still replaces the old one:
  MCXA156VLL_0P29K moved to Rev. 3.0 the same day (16,762 records). The MCX N mask 1P02G sheet the records cite (MCXNx4x_1P02G Rev. 2.0) is no longer served; its successor MCXN_1P02G needs an NXP account, so the records stay on Rev. 2.0 and `sources/nxp.yaml` marks the old file `not_available_since` (maintainer's decision, 2026-12-15). nRF51822, MCX N mask 0P02G and new TI MSPM0 work
  move to section 3.
  Opened for MSP430 on 2026-12-17 by the maintainer (a human decision):
  the TI MSP430 errata sheets not yet in the data (FR57xx, most of F2xx,
  F1xx and F4xx, and the rest of F5xx/F6xx) are added to `main` before 1.0,
  so the TI record and family counts above grow with them. This opens no
  other vendor or family.
- [x] **Licence (P8).** Decided 2026-12-13: `data/` is CC BY 4.0 except
  `data/espressif/`, which is CC BY-SA 4.0 (README "License").
- [x] **Package date codes (P23).** Decided 2026-12-15 by the maintainer:
  1.0 carries the optional `date_code` field, filled for the 18 ST records
  whose limitation depends on the package date code.
- [x] **STM32MP1 and STM32MP2.** Decided 2026-12-15: out of 1.0, since they
  are Cortex-A MPUs. Their records and maps are kept on branch
  `parked/stm32mp`.
- [x] **End-to-end MCP client eval.** Done 2026-12-15 (#346): `evals/`
  runs a fixed question set through the MCP client over stdio; the
  results are kept in `evals/results/`. Original item: Connect a real MCP client (for example
  with the README's `claude mcp add` line) and ask a fixed set of questions:
  a full part number per vendor, a question for a known silicon revision, a
  peripheral filter, a free-text search and an NXP reference-only chip. Keep
  the questions, the expected record ids and the results in the repository so
  the eval can be run again on the release commit.
  What it measures: whether the right records come back for a question, so it
  is a retrieval and regression test. It does not measure whether an agent
  that has these errata writes better code. That is enough for 1.0 (the
  maintainer agreed on 2026-12-15); a behaviour eval is listed under "Not
  planned yet".
- [x] **Clean install check.** 2026-12-15, with an empty uv cache: the
  README's `uvx --from git+https://github.com/BLogic-Microelectronic/Errata-MCP errata-guard --help` (the names before the rename to mcu-errata-mcp)
  built and ran main (f92b408). Over stdio the server answered `initialize`,
  listed five tools (`list_chips`, `get_errata`, `get_workaround`,
  `check_before_coding`, `search_errata`), and
  `check_before_coding(chip="STM32F407VG", peripheral="i2c")` returned six
  errata. Repeat on the release commit.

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
  CONTRIBUTING.md. Weekly checks exist for ST (`st_freshness.py`), TI
  (`ti_freshness.py`) and Espressif; Nordic has `nordic_freshness.py`. Every
  pull request also compares each ST and TI record with the summary table of
  its PDF (`importers/source_tables.py`, a CI job). Still
  open: the Nordic check compares only the anomaly list, because a front page
  has no version number, and it has not run against the real pages yet:
  docs.nordicsemi.com answers GitHub's runners with HTTP 403, so its workflow
  is manual only.
- **Tests and coverage table.** Per-family data tests in the style of
  `tests/core/test_nordic_data.py`, and the README coverage table generated
  from the data so it cannot drift. *Done:* every family has data tests
  (`tests/core/test_nordic_*`, `tests/query/test_real_data*.py`), and
  `tests/core/test_coverage_doc.py` fails when [docs/COVERAGE.md](docs/COVERAGE.md)
  and the data disagree on chip groups, record counts, document counts or
  cited revisions. Since 2026-12-15 the counts live only on that page; the
  README describes the data without them.

## 3. Chip backlog

Starts after sections 1 and 2 are done. Each line is one PR. "To verify" means the document id
and revision come from the shortlist and have not been checked yet.

### STM32

The STM32 microcontroller lines done so far are on `main`;
[docs/COVERAGE.md](docs/COVERAGE.md) lists each chip group with the document
revision and date its records reflect. Where the shortlist named an
older revision (ES0182 Rev 18, ES0222 Rev 7), the repository keeps the newer
one. ES096 and ES0340 also cover the STM32F101 and STM32F102 lines, which
their records name.
The STM32MP1 and STM32MP2 microprocessors (ES0438, ES0539, ES0598, ES0628; their records and
revision maps) left `main` on 2026-12-15 because 1.0 covers microcontrollers only. They
are kept, unchanged, on branch `parked/stm32mp` as possible scope after 1.0.

### ESP32

Already on `main`: every chip in Espressif's esp-chip-errata (ESP32, ESP32-S2,
ESP32-S3, ESP32-C2/ESP8684, ESP32-C3, ESP32-C5, ESP32-C6, ESP32-C61, ESP32-H2,
ESP32-P4 and ESP32-S31). Nothing from the ESP32 list is open.

### Later

TI MSPM0 (from the earlier improvement list, B-016): MSPM0G3x0x and MSPM0G1x0x
from SLAZ742 and MSPM0L110x and MSPM0L13xx from SLAZ741 and
MSPM0C1103/1104 with MSPS003F3/F4 from SLAZ753 and MSPM0G351x, MSPM0G151x and
MSPM0G3529 from SLAZ758, MSPM0H3215/3216 from SLAZ763 and MSPM0L222x/L122x
from SLAZ755 and MSPM0L111x from SLAZ759 and MSPM0L112x/L211x from SLAZ766 and
MSPM0G321x/G320x/G121x/G120x from SLAZ771 are on `main`. Two sheets were read
and left out on purpose: SLVSJM6A (MSPM0G511x/G5187) gives its revision date
as September 31, 2026, which is not a real date, and its errata table columns
(Rev B, Rev C) do not match its die revision table (A, B); SLAZ761 Rev D
(MSPM0C1105/1106) gives only "November 2026" with no day. Records need a full
date, so both wait for a corrected or fuller revision. SLAZ754 Rev B
(MSPM0L130x-Q1) is left out for the same reason: it gives only "August 2025".
Other MSPM0 parts with their own errata sheets are not started.

TI items checked on 2026-12-13 against the nine documents (SHA-256 matches
`sources/ti.yaml`). Every TI record with a workaround now has
`workaround.steps`, written from each record's own document. The three
advisory ids the first TI freshness run flagged need no record: SLAZ741E only
mentions GPIO_ERR_05 inside another advisory's workaround, and SLAZ755D and SLAZ758E
state that I2C_ERR_01 and UART_ERR_02 do not affect those devices (their rows
carry no check mark). SLAZ766A likewise describes UNICOMMUART_ERR_08 and
UNICOMMUART_ERR_11 without listing them as affecting the device.

## Not planned yet

Agent behaviour eval: give a coding agent tasks where a known erratum matters
(for example an I2C driver on an affected STM32 revision), once with the MCP
server and once without, and score whether the code avoids or works around the
erratum. The 1.0 eval only checks that the right records come back. Fourteen
tasks ran on 2026-12-16 with three runs per condition (`evals/behaviour/`):
42 of 42 answers applied the workaround with the server and 14 of 42 without.
The gap comes from errata the model did not know. It is still a small,
hand-picked set scored by text patterns; a fuller eval needs more tasks and
checks that do not depend on how the code is written.

Distribution work (PyPI package, git tags, GitHub releases, Dockerfile, Glama
configuration) waits until the maintainers ask for it.
