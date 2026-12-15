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

- **Nordic nRF52.** nRF52840 (63 records), nRF52832 (73), nRF52833 (42),
  nRF52820 (29), nRF52811 (44), nRF52810 (38) and nRF52805 (31) are in. That
  covers every nRF52 chip with an errata document on docs.nordicsemi.com.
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
- [x] **Licence (P8).** Decided 2026-12-13: `data/` is CC BY 4.0 except
  `data/espressif/`, which is CC BY-SA 4.0 (README "License").
- [x] **Package date codes (P23).** Decided 2026-12-15 by the maintainer:
  1.0 carries the optional `date_code` field, filled for the 18 ST records
  whose limitation depends on the package date code.
- [x] **STM32MP1 and STM32MP2.** Decided 2026-12-15: out of 1.0, since they
  are Cortex-A MPUs. Their 350 records and maps are kept on branch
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
  `tests/core/test_readme_coverage.py` fails when the README table and the
  data disagree on chip groups, record counts or cited revisions.

## 3. Chip backlog

Starts after sections 1 and 2 are done. Each line is one PR. "To verify" means the document id
and revision come from the shortlist and have not been checked yet.

### STM32

Already on `main`: STM32F405/407 and STM32F415/417 (ES0182 Rev 19, 2026-07-17), STM32F401xB/C
(ES0222 Rev 9, 2025-02-25, 67 records), STM32F401xD/E (ES0299 Rev 6,
2025-02-25, 66 records), STM32F411xC/xE (ES0287 Rev 6, 2025-02-25,
65 records), STM32F446xC/xE (ES0298 Rev 8, 2025-02-25, 83 records), STM32F427xx/STM32F429xx (ES0206 Rev 24, 2026-07-16, 95 records), STM32F103x8/B (ES096 Rev 15, 2022-03-30, 59 records) and
STM32F103xC/D/E (ES0340 Rev 17, 2022-06-28, 76 records), STM32G431xx (ES0431 Rev 10, 2026-11-02, 62 records) and STM32G474xx (ES0430 Rev 10, 2026-11-02, 73 records) and STM32L476xx/STM32L486xx (ES0250 Rev 13, 2025-05-26, 132 records) and STM32H742/H743/H750/H753 (ES0392 Rev 16, 2026-10-30, 158 records) and STM32H745/H747/H755/H757 (ES0445 Rev 7, 2026-10-30, 116 records) and STM32G071xx (ES0418 Rev 6, 2026-09-29, 54 records) and STM32U575xx/STM32U585xx (ES0499 Rev 12, 2026-06-24, 99 records) and STM32H562xx/STM32H563xx/STM32H573xx (ES0565 Rev 9, 2026-11-02, 110 records) and STM32H503CB/EB/KB/RB (ES0561 Rev 6, 2026-04-03, 57 records) and STM32G031xx (ES0487 Rev 7, 2026-09-29, 46 records) and STM32U535xx/STM32U545xx (ES0587 Rev 6, 2026-07-01, 60 records) and STM32G0B1xx (ES0548 Rev 4, 2026-09-29, 58 records) and STM32G070xx (ES0468 Rev 6, 2026-09-29, 41 records) and STM32G0B0xx (ES0547 Rev 4, 2026-09-29, 44 records) and STM32H523xx/STM32H533xx (ES0621 Rev 3, 2026-01-05, 84 records) and STM32H543xx/STM32H553xx (ES0683 Rev 1, 2026-06-26, 45 records) and STM32U595/U599/U5A5/U5A9 (ES0553 Rev 6, 2026-06-30, 78 records) and STM32G081xx (ES0412 Rev 6, 2026-09-29, 54 records) and STM32G061xx (ES0546 Rev 4, 2026-09-29, 47 records) and STM32G0C1xx (ES0549 Rev 4, 2026-09-29, 58 records) and STM32U5Fxxx/STM32U5Gxxx (ES0595 Rev 4, 2026-07-01, 74 records) and STM32G041xx (ES0488 Rev 7, 2026-10-01, 46 records) and STM32H5Exxx/STM32H5Fxxx (ES0639 Rev 1, 2026-02-19, 51 records) and STM32G030xx (ES0486 Rev 7, 2026-10-01, 41 records) and STM32G050xx (ES0544 Rev 4, 2026-10-05, 40 records) and STM32G051xx (ES0545 Rev 4, 2026-10-05, 47 records) and STM32F030x4/x6/x8/xC (ES0219 Rev 6, 2024-03-27, 47 records) and STM32F070x6/xB (ES0291 Rev 4, 2020-12-03, 45 records) and STM32F031x4/x6 (ES0236 Rev 5, 2020-11-27, 51 records) and STM32F051x4/x6/x8 (ES0202 Rev 6, 2020-11-27, 55 records) and STM32F042x4/x6 (ES0243 Rev 4, 2020-12-01, 47 records) and STM32F091xB/xC (ES0282 Rev 4, 2020-12-02, 44 records) and STM32L431xx/L432xx/L433xx/L442xx/L443xx (ES0318 Rev 11, 2024-12-06, 86 records) and STM32L412xx/L422xB (ES0456 Rev 6, 2024-11-22, 71 records) and STM32L451xx/L452xx/L462xx (ES0387 Rev 11, 2024-12-06, 81 records) and STM32L496xx/L4A6xx (ES0335 Rev 19, 2024-12-09, 86 records) and STM32L4Rxxx/L4Sxxx (ES0393 Rev 10, 2022-03-11, 97 records) and STM32L4P5xx/L4Q5xx (ES0510 Rev 4, 2023-05-09, 71 records) and STM32H723/H733/H725/H735/H730 (ES0491 Rev 9, 2024-06-17, 98 records) and STM32H7A3/H7B3/H7B0 (ES0478 Rev 12, 2025-07-03, 63 records) and STM32F412xE/xG (ES0305 Rev 15, 2025-02-14, 72 records) and STM32F413xG/xH/STM32F423xH (ES0372 Rev 8, 2026-04-08, 71 records) and STM32H7R3/H7R7/H7S3/H7S7 (ES0596 Rev 10, 2026-05-21, 98 records) and STM32H7P4/H7P5 (ES0678 Rev 1, 2026-10-23, 35 records) and STM32F469xx/F479xx (ES0321 Rev 14, 2026-07-17, 90 records) and STM32F410x8/xB (ES0325 Rev 7, 2025-02-14, 58 records) and STM32F071x8/xB (ES0234 Rev 5, 2020-11-27, 53 records) and STM32F072x8/xB (ES0223 Rev 6, 2020-10-12, 59 records) and STM32F078CB/RB/VB (ES0262 Rev 4, 2020-10-12, 53 records) and STM32F098CC/RC/VC (ES0283 Rev 4, 2020-10-09, 43 records) and STM32F038x6 (ES0265 Rev 5, 2020-10-07, 50 records) and STM32F048C6/G6/T6 (ES0264 Rev 4, 2020-10-15, 45 records) and STM32F058C8/R8 (ES0263 Rev 4, 2020-10-15, 55 records). ES096 and ES0340 also cover the STM32F101x8/B,
STM32F102x8/B and STM32F101xC/D/E lines, which their records name. The shortlist named ES0182 Rev 18 and ES0222 Rev 7;
the repository keeps the newer revisions.
STM32G491xx/STM32G4A1xx (ES0523 Rev 7, 2026-11-02, 57 records), STM32C031x4/x6 (ES0568 Rev 4,
2023-06-22, 31 records) and STM32F101xF/G with STM32F103xF/G XL-density (ES0346 Rev 7, 2022-07-22,
67 records) are added as well, and STM32F205/F207 with STM32F215/F217 (ES0005 Rev 12,
2026-07-22, 68 records) in the new family directory `data/st/stm32f2`.
STM32F301x6/x8 (ES0237 Rev 8, 2019-02-28, 39 records), STM32F302xD/xE (ES0284 Rev 5,
2018-12-17, 27 records) and STM32F398VE (ES0297 Rev 5, 2018-12-17, 29 records) are added in
`data/st/stm32f3`.
The STM32MP1 and STM32MP2 microprocessors (ES0438, ES0539, ES0598, ES0628; 350 records and
their revision maps) left `main` on 2026-12-15 because 1.0 covers microcontrollers only. They
are kept, unchanged, on branch `parked/stm32mp` as possible scope after 1.0.
The rest of the STM32F7 line is added in data/st/stm32f7: STM32F745/F746/F756 with STM32F750x8
(ES0290 Rev 7, 2019-07-18, 36 records) and STM32F722/F723/F732/F733 with STM32F730x8 (ES0360 Rev 5,
2020-02-05, 26 records).

### ESP32

Already on `main`: ESP32 (v3.1), ESP32-S3 (v1.4), ESP32-C3 (v1.4), ESP32-S2
(v1.2, 9 records), ESP32-C6 (v1.3, 10 records) and ESP32-H2 (v1.4,
16 records) and ESP32-P4 (v1.6, 16 records) and ESP32-C5 (v1.3, 6 records) and
ESP32-C61 (v1.0, 1 record) and ESP32-S31 (v0.4, 5 records) and ESP32-C2
(ESP8684; v1.5, 3 records), all from Espressif's esp-chip-errata. Every
document in esp-chip-errata is now in the data; nothing from the ESP32 list is
open.

### Later

TI MSPM0 (from the earlier improvement list, B-016): MSPM0G3x0x and MSPM0G1x0x
from SLAZ742 Rev H (87 records) and MSPM0L110x and MSPM0L13xx from SLAZ741
Rev E (80 records) and MSPM0C1103/1104 with MSPS003F3/F4 from SLAZ753 Rev D
(55 records) and MSPM0G351x, MSPM0G151x and MSPM0G3529 from SLAZ758 Rev E
(71 records), MSPM0H3215/3216 from SLAZ763 Rev B (41 records) and
MSPM0L222x/L122x from SLAZ755 Rev D (75 records) and MSPM0L111x from SLAZ759
Rev B (59 records) and MSPM0L112x/L211x from SLAZ766 Rev A (43 records) and
MSPM0G321x/G320x/G121x/G120x from SLAZ771 Rev A (50 records) are on `main`. Two sheets were read and left out on
purpose: SLVSJM6A (MSPM0G511x/G5187) gives its revision date as
September 31, 2026, which is not a real date, and its errata table columns
(Rev B, Rev C) do not match its die revision table (A, B); SLAZ761 Rev D
(MSPM0C1105/1106) gives only "November 2026" with no day. Records need a full
date, so both wait for a corrected or fuller revision. SLAZ754 Rev B
(MSPM0L130x-Q1) is left out for the same reason: it gives only "August 2025". Other MSPM0 parts with
their own errata sheets are not started.

TI items checked on 2026-12-13 against the nine documents (SHA-256 matches
`sources/ti.yaml`). All 503 TI records with a workaround now have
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
erratum. The 1.0 eval only checks that the right records come back.

Distribution work (PyPI package, git tags, GitHub releases, Dockerfile, Glama
configuration) waits until the maintainers ask for it.
