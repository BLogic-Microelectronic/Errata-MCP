<p align="center">
  <img src="docs/assets/banner.svg" alt="mcu-errata-mcp: a pixel-art microcontroller with a bug under a magnifying glass" width="860">
</p>

<h1 align="center">mcu-errata-mcp</h1>

<p align="center"><strong>Microcontroller silicon errata for AI coding agents, served over MCP.</strong></p>

<p align="center">
  <a href="#quick-start">Install</a> ·
  <a href="#tools">Tools</a> ·
  <a href="#reading-an-answer">Answers</a> ·
  <a href="#data-coverage">Data</a> ·
  <a href="#how-the-data-is-made-and-checked">Checks</a> ·
  <a href="#licensing">Licence</a> ·
  <a href="ROADMAP.md">Roadmap</a>
</p>

<p align="center">
  <a href="https://github.com/BLogic-Microelectronic/mcu-errata-mcp/actions/workflows/ci.yml"><img src="https://github.com/BLogic-Microelectronic/mcu-errata-mcp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/BLogic-Microelectronic/mcu-errata-mcp/actions/workflows/source-links.yml"><img src="https://github.com/BLogic-Microelectronic/mcu-errata-mcp/actions/workflows/source-links.yml/badge.svg" alt="Source links check"></a>
  <a href="https://github.com/BLogic-Microelectronic/mcu-errata-mcp/actions/workflows/source-files.yml"><img src="https://github.com/BLogic-Microelectronic/mcu-errata-mcp/actions/workflows/source-files.yml/badge.svg" alt="Source files check"></a>
  <a href="#data-coverage"><img src="https://img.shields.io/badge/errata_records-16762-blue" alt="Errata records"></a>
  <a href="#at-a-glance"><img src="https://img.shields.io/badge/manufacturers-6-blue" alt="Manufacturers"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP-stdio_server-8A2BE2" alt="MCP"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-3776AB" alt="Python"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-Apache--2.0-green" alt="Code licence"></a>
  <a href="data/LICENSE"><img src="https://img.shields.io/badge/data-CC_BY_4.0-green" alt="Data licence"></a>
  <a href="ROADMAP.md"><img src="https://img.shields.io/badge/status-pre--1.0-orange" alt="Status"></a>
</p>

---

mcu-errata-mcp is a
[Model Context Protocol](https://modelcontextprotocol.io) (MCP) server, run as
the `mcu-errata-mcp` command, that answers one question while an agent writes
firmware: *which hardware bugs that the chip vendor has officially
acknowledged affect the part and the peripheral I am coding for, and how do I
work around them?*

The answers come from structured records written from the vendors' own errata
sheets: 16,762 records for 430 chip groups from
STMicroelectronics, Texas Instruments, NXP, Nordic Semiconductor, Espressif and
Raspberry Pi. Every record cites the document, its revision, date and section,
with a link.

> **Status: pre-1.0.** The tools and the data format are stable enough to use,
> but the package is not on PyPI yet and there is no tagged release. See the
> [1.0 checklist](ROADMAP.md#10-checklist).

## Contents

- [What it is](#what-it-is)
- [Why it exists](#why-it-exists)
- [At a glance](#at-a-glance)
- [Quick start](#quick-start)
- [Tools](#tools)
- [Reading an answer](#reading-an-answer)
- [How the data is made and checked](#how-the-data-is-made-and-checked)
- [Licensing](#licensing)
- [Data coverage](#data-coverage)
- [Repository layout](#repository-layout)
- [Development](#development)
- [Contributing](#contributing)
- [Roadmap and limits](#roadmap-and-limits)
- [Disclaimer](#disclaimer)

## What it is

A *silicon erratum* is a bug in the chip itself: a peripheral that drops a
byte in one corner case, a flag that is set too late, a calibration value that
was never programmed on early parts. Vendors list them in errata sheets
(ST calls them device errata or limitations, TI silicon errata or advisories,
Nordic anomalies, NXP mask set errata), usually with a workaround.

mcu-errata-mcp turns those sheets into short, structured, machine-readable
records and serves them over MCP, so that Claude Code, Cursor or any other MCP
client can look them up before writing driver code. Each record says:

- which part numbers and **silicon revisions** are affected, and which
  revision fixed it;
- which **peripheral** it concerns (`adc`, `i2c`, `can`, `usb_otg`, ... from a
  fixed vocabulary in [`schema/peripherals.yaml`](schema/peripherals.yaml));
- the **trigger conditions** that must all hold for the bug to appear;
- the **workaround**, as a one-line summary and concrete steps;
- whether the problem is visible in code (`static`), depends only on the
  revision (`revision_check`) or only in documentation;
- the **source**: document id, revision, date, section and link.

The scope is deliberately narrow: errata only. This is not a register checker,
an SVD database or a datasheet search engine.

## Why it exists

Errata sheets are long PDFs that few people read before writing a driver, and
an AI coding agent reads them even less. The result is code that works on the
bench and fails in the field on one silicon revision. With this server the
agent asks first:

1. A developer asks the agent: *"Set up I2C on an STM32F407VG."*
2. Before writing code the agent calls
   `check_before_coding(chip="STM32F407VG", peripheral="i2c")`.
3. The server returns the I2C errata of that chip, most important first, with
   the conditions under which each one bites and how to avoid it.
4. The agent writes the driver with the workarounds applied and cites each
   erratum id in a code comment, so a reviewer can check it.

## At a glance

| Manufacturer | Product lines | Chip groups | Records | Source documents | Record type | Data licence |
| --- | --- | ---: | ---: | ---: | --- | --- |
| STMicroelectronics (STM32) | STM32 MCUs (31 families) | 132 | 6,828 | 122 | Full | CC BY 4.0 |
| Texas Instruments | MSP430, MSPM0, TM4C, C2000, Hercules, SimpleLink CC13xx/CC26xx, AM13E | 185 | 8,041 | 188 | Full | CC BY 4.0 |
| NXP | LPC, MCX, Kinetis K, i.MX RT | 84 | 1,170 | 85 | Reference-only | CC BY 4.0 |
| Nordic Semiconductor | nRF52, nRF53, nRF54L, nRF91 | 16 | 564 | 23 | Full | CC BY 4.0 |
| Espressif (ESP32) | ESP32 series (11 chips) | 11 | 112 | 11 | Full | CC BY-SA 4.0 |
| Raspberry Pi | RP2040, RP2350 | 2 | 47 | 2 | Reference-only | CC BY 4.0 |
| **Total** | | **430** | **16,762** | **431** | | |

A *chip group* is the set of part numbers one errata sheet covers (for example
STM32F405/407/415/417 for ST ES0182). *Full* records carry the description,
trigger conditions and workaround in our own words; *reference-only* records
carry the erratum id, revisions, peripheral and the section to read, because
the vendor's terms do not allow summaries (see [Licensing](#licensing)).

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer. You
do not need to install Python yourself: when the system has no suitable
version, `uvx` downloads one. The package is not on PyPI yet, so it runs
straight from GitHub:

```sh
uvx --from git+https://github.com/BLogic-Microelectronic/mcu-errata-mcp mcu-errata-mcp --help
```

The server speaks MCP over stdio. Options: `--data-dir DIR` to serve another
data directory (or set `MCU_ERRATA_MCP_DATA_DIR`), `--no-extensions` to load
only the core tools.

The project was called errata-guard before 2026-12-15. Configs that still
start the `errata-guard` command, set `ERRATA_GUARD_DATA_DIR` or register an
extension in the `errata_guard.extensions` group keep working. The Python
package itself is now `mcu_errata_mcp`.

### Claude Code

```sh
claude mcp add mcu-errata-mcp -- uvx --from git+https://github.com/BLogic-Microelectronic/mcu-errata-mcp mcu-errata-mcp
```

Or share it with your team in the project's `.mcp.json`:

```json
{
  "mcpServers": {
    "mcu-errata-mcp": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/BLogic-Microelectronic/mcu-errata-mcp", "mcu-errata-mcp"]
    }
  }
}
```

### Cursor

Add the same block to `.cursor/mcp.json` in the project, or to
`~/.cursor/mcp.json` for all projects.

### Other MCP clients

Any client that can start a stdio server works: the command is `uvx` and the
arguments are `--from git+https://github.com/BLogic-Microelectronic/mcu-errata-mcp mcu-errata-mcp`.
From a local clone, `uv run mcu-errata-mcp` does the same.

### Make the agent use it

Add a line like this to your project instructions (`CLAUDE.md`, Cursor rules,
`AGENTS.md`):

> Before writing or changing code for a microcontroller peripheral, call
> mcu-errata-mcp `check_before_coding` with the exact part number, the
> peripheral and the silicon revision if known, apply the workarounds it
> returns and cite each erratum id in a comment.

Clients that support MCP prompts can use the `errata_aware_coding` prompt
instead of writing the rule yourself.

## Tools

The core server has three tools; the query extension
([`src/query/`](src/query/README.md), loaded by default) adds two more and a
prompt. Chip names are forgiving: full part numbers with package suffixes
(`STM32F407VGT6`), series (`STM32F407`), modules (`ESP32-S3-WROOM-1`) and
ESP-IDF target names (`esp32s3`) all resolve to the right chip group.

| Tool | Use it to |
| --- | --- |
| [`check_before_coding`](#check_before_coding) | get one peripheral's errata before coding it (the main tool) |
| [`get_errata`](#get_errata) | list a chip's errata, optionally for one revision and peripheral |
| [`get_workaround`](#get_workaround) | read one erratum in full |
| [`search_errata`](#search_errata) | search by free text, errata id or vendor number |
| [`list_chips`](#list_chips) | see which chips have data and how to read their silicon revision |
| prompt `errata_aware_coding` | tell the agent to check errata first and cite workarounds |

### `check_before_coding`

`check_before_coding(chip, peripheral, silicon_revision?)` returns the errata
that can affect one peripheral of one chip, most important first, with the
description, trigger conditions, workaround steps and the source to cite.
Peripheral synonyms (`twai` for `can`, `ledc` for `pwm`, ESP-IDF names such as
`adc_continuous`) are understood. The silicon revision can be a name (`Z`,
`v0.2`), the value software reads from the chip (STM32 `REV_ID` `0x1007`,
ESP-IDF's `301` for v3.1, a Nordic build code such as `QIAA-F00`) or a line of
tool output such as esptool's `Chip is ESP32-D0WD-V3 (revision v3.1)`.

Example: `check_before_coding(chip="ESP32-S3", peripheral="adc", silicon_revision="v0.2")`

```json
{
  "chip": {"vendor": "espressif", "family": "esp32s3", "part_numbers": ["ESP32-S3"]},
  "peripheral": "adc",
  "silicon_revision": "v0.2",
  "count": 1,
  "errata": [
    {
      "id": "espressif-esp32s3-adc-adc2-digital-controller-dma",
      "title": "SAR ADC2 cannot be used with the digital controller (DMA)",
      "affected_silicon_revisions": ["v0.0", "v0.1", "v0.2"],
      "affects_all_revisions": true,
      "fixed_in_revision": null,
      "detectability": "static",
      "description": "The digital (DMA) controller of SAR ADC2 can receive a false sampling-enable signal and then stop working.",
      "trigger_conditions": ["SAR ADC2 is driven by the digital controller (DMA / continuous mode)"],
      "workaround": {
        "status": "available",
        "summary": "Drive SAR ADC2 from the RTC controller (single/oneshot reads), not the digital controller.",
        "steps": ["Control SAR ADC2 from the RTC controller instead of the digital controller."]
      },
      "source": "esp-chip-errata-esp32s3 rev v1.4 (2026-12-11), section ADC-183",
      "source_url": "https://docs.espressif.com/projects/esp-chip-errata/en/latest/esp32s3/03-errata-description/shared/sar-adc-adc2-not-work.html",
      "impact": "functional",
      "vendor_ref": "ADC-183"
    }
  ],
  "notes": ["Apply each workaround that fits your code and add a comment next to it naming the errata id and source, e.g. '// Workaround for <id> (<source>)'."]
}
```

(Shortened: the full answer also lists the cited documents.)

### `get_errata`

`get_errata(chip, silicon_revision?, peripheral?)` lists a chip's errata.
Without a revision every revision is included and a note says how to read the
revision from the chip. Errata the source lists only for other parts of the
same group (for example Ethernet errata on an STM32F405, which has no Ethernet
MAC) are left out, with a note. A chip with more than 30 errata and no
peripheral gets short entries and a count per peripheral; ask again with a
peripheral, or call `get_workaround`, for the details.

Example: `get_errata(chip="STM32F407VG", silicon_revision="0x1007", peripheral="i2c")`
answers for revision 2 (the REV_ID value is translated) with six I2C errata,
the first of them:

```json
{
  "id": "st-stm32f4-i2c-data-valid-time-no-ovr",
  "title": "I2C target can violate data valid time without setting OVR",
  "peripheral": "i2c",
  "affected_silicon_revisions": ["A", "Z", "1", "2", "Y", "4", "5", "6"],
  "fixed_in_revision": null,
  "detectability": "static",
  "workaround_status": "available",
  "workaround": "Enable clock stretching if the controller allows it, or write DR immediately after TXE/ADDR using a high-priority interrupt.",
  "source": "ES0182 rev 19 (2026-07-17), section 2.10.5",
  "source_url": "https://www.st.com/resource/en/errata_sheet/es0182-stm32f405407xx-and-stm32f415417xx-device-errata-stmicroelectronics.pdf"
}
```

### `get_workaround`

`get_workaround(errata_id)` returns one erratum in full: description, trigger
conditions, workaround summary and steps, software that already applies the
workaround (`handled_by`, for example an ESP-IDF version), package date codes
if the erratum is limited to some, and the complete source reference.

### `search_errata`

`search_errata(query, chip?, limit?)` takes free text (`"twai bus-off"`,
`"I2C analog filter"`), an errata id or a vendor's own number (`GPIO-3.14`,
`ERR052403`), optionally limited to one chip. Example:
`search_errata(query="I2C analog filter", limit=3)` finds
`st-stm32l4-431-i2c3-filter-needs-pc0-pc1` ("I2C3 analog filter needs both PC0
and PC1 set to I2C3", ES0318 section 2.16.11) and two related ST records, and
says how many more `i2c` errata did not match the other words.

### `list_chips`

`list_chips(vendor?, family?, offset?, limit?)` lists the chip groups with
errata data and their errata counts. With a vendor or family it also gives
each group's silicon revisions, the values software reads for them and where
to read them. Example: `list_chips(vendor="raspberrypi")` shows that the
RP2040 revision is the bootrom version byte at `0x00000013` (B0 = 1, B1 = 2,
B2 = 3) and the RP2350 revision is `SYSINFO CHIP_ID.REVISION`. Answers are
paged (`next_offset`).

### Prompt `errata_aware_coding`

`errata_aware_coding(chip?, peripheral?)` is an MCP prompt that tells the
agent to call `check_before_coding` before coding a peripheral and to cite
each applied workaround in a code comment.

## Reading an answer

- **Silicon revisions.** Each chip group has a revision map
  (`data/<vendor>/<family>/revisions-*.yaml`) that names its revisions, the
  value software reads for each and where to read it. Where two revisions
  read the same value (for example STM32F407 revisions Y and 4, both
  `0x100F`), a lookup by that value answers for both and says so; the package
  marking tells them apart. Where a value is ambiguous for the errata, it is
  refused and the answer explains why.
- **Only some batches.** `partially_affected_revisions` and
  `partially_affected_note` mark revisions the document says are affected
  only in some lots.
- **Package date codes.** Some ST limitations affect only parts with certain
  package date codes, the manufacturing year and week printed on the chip
  (for example an STM32L476 HSI trim limit up to date code 609). Those records
  carry a `date_code` field (`format: YWW`, `before` or `through`, optional
  `from`, `also` and `note`), and the tools add a note telling the agent to ask
  for the date code on the package and to treat the part as affected when it
  is unknown.
- **Already handled by software.** `handled_by` names software that already
  applies the workaround where the document says so (ESP-IDF versions, for
  example); `check_before_coding` mentions it.
- **Impact.** `impact` (`data_corruption`, `hang_or_reset`, `functional`,
  `performance`, `security`, `cosmetic`, `hardware_damage`) is set only when
  the document states the effect.
- **Unverified fields.** `unverified_fields` lists values that could not be
  confirmed from the document. The tools pass the list on; treat those values
  as a hint and check the source.
- **Reference-only records** (NXP, Raspberry Pi) have the title "reference
  only, read the source document", `workaround_status: not_summarized` and a
  page number: the answer tells the agent which erratum to read and where,
  not what it says.

## How the data is made and checked

The records are written by AI agents from the vendors' source documents and
checked by tests, under the rules in [CONTRIBUTING.md](CONTRIBUTING.md):
nothing is invented, vendor text is not copied, dates and revisions are copied
exactly, and anything that could not be confirmed is marked unverified.

Checks that run on every pull request ([CI](.github/workflows/ci.yml)):

- **Schema and cross-file validation** (`mcu-errata-mcp-validate`): every record
  and revision map matches the JSON Schema in [`schema/`](schema/README.md),
  revisions named in records exist in the map, peripherals are canonical.
- **Source manifest** (`importers/sources.py --check`): every document the
  data cites is listed once in `sources/<vendor>.yaml` with the same revision,
  date and link, and for PDFs the SHA-256 of the file the records were written
  from.
- **Records against the source tables** (`importers/source_tables.py`): every
  ST and TI record is compared with the summary table of the PDF it cites
  (ST's "Summary of device limitations", TI's advisory tables). A table row
  with no record, a record with no row, or affected revisions or a workaround
  status that differ from the table fail the check.
- **Link checks** (`mcu-errata-mcp-report`): every source link is https and on
  the vendor's own document host, and all records of one document cite the
  same revision and date.
- **Tests** (`pytest`, Python 3.11, 3.13 and 3.15: the oldest and newest
  supported versions and one in between): about 2,100 tests, including
  per-family data tests, the README coverage table below and the MCP tools.

Scheduled checks ([`.github/workflows/`](.github/workflows/)), every Monday:

- **Source links check**: fetches every source URL; a broken link fails the
  run, a site that refuses automated clients is listed as not checked.
- **Source files check**: downloads each PDF and fails when a file changed
  under the same link, so a silently updated errata sheet is noticed.
- **ST, TI and Espressif upstream checks**: look for newer revisions of the
  cited documents (the Nordic check runs by hand).

Two more kinds of evidence are kept in the repository:

- **Sample checks** ([`reports/sample-checks/`](reports/sample-checks/README.md)):
  randomly drawn records are read against their documents by hand and the
  verdicts are kept; a test fails if a checked record changes afterwards.
- **MCP client eval** ([`evals/`](evals/README.md)): a fixed set of questions
  run through a real MCP client over stdio, with the expected record ids and
  the results.

## Licensing

| Part | Licence |
| --- | --- |
| Code (everything outside `data/`) | [Apache-2.0](LICENSE) |
| Data under `data/` | [CC BY 4.0](data/LICENSE) |
| Data under `data/espressif/` | [CC BY-SA 4.0](data/espressif/LICENSE), because it summarises Espressif's CC BY-SA 4.0 errata documents |

Errata records are summaries in our own words with links to the vendor
documents; they are not copies of vendor text. NXP's terms allow its documents
to be reproduced only unmodified, and the Raspberry Pi datasheets are
CC BY-ND 4.0 (no derivatives), so their records are **reference-only**: they keep the erratum id,
revisions, our peripheral class and the section and page, and send the reader
to the vendor's document for the text. Always check the cited vendor document
for the final word.

## Data coverage

Every chip group with data, with the document its records come from and the
revision and date they reflect. Click a manufacturer to open its table; the
notes under each table say how to give the silicon revision and list the
known gaps. Planned families and their order are in [ROADMAP.md](ROADMAP.md).

### STMicroelectronics (STM32)

132 chip groups, 6,828 records from 122 documents.

<details>
<summary>All 132 STMicroelectronics (STM32) chip groups</summary>

| Chips | Source document | Revision (date) | Records |
| --- | --- | --- | --- |
| STM32F405xx, STM32F407xx, STM32F415xx, STM32F417xx | ST ES0182 | Rev 19 (2026-07-17) | 91 |
| STM32F401xB, STM32F401xC | ST ES0222 | Rev 9 (2025-02-25) | 67 |
| STM32F401xD, STM32F401xE | ST ES0299 | Rev 6 (2025-02-25) | 66 |
| STM32F411xC, STM32F411xE | ST ES0287 | Rev 6 (2025-02-25) | 65 |
| STM32F446xC, STM32F446xE | ST ES0298 | Rev 8 (2025-02-25) | 83 |
| STM32F427xx, STM32F429xx | ST ES0206 | Rev 24 (2026-07-16) | 95 |
| STM32F412xE, STM32F412xG | ST ES0305 | Rev 15 (2025-02-14) | 72 |
| STM32F413xG, STM32F413xH, STM32F423xH | ST ES0372 | Rev 8 (2026-04-08) | 71 |
| STM32F469xx, STM32F479xx | ST ES0321 | Rev 14 (2026-07-17) | 90 |
| STM32F410x8, STM32F410xB | ST ES0325 | Rev 7 (2025-02-14) | 58 |
| STM32G071xx | ST ES0418 | Rev 6 (2026-09-29) | 54 |
| STM32G070xx | ST ES0468 | Rev 6 (2026-09-29) | 41 |
| STM32G031xx | ST ES0487 | Rev 7 (2026-09-29) | 46 |
| STM32G0B1xx | ST ES0548 | Rev 4 (2026-09-29) | 58 |
| STM32G0B0xx | ST ES0547 | Rev 4 (2026-09-29) | 44 |
| STM32G081xx | ST ES0412 | Rev 6 (2026-09-29) | 54 |
| STM32G061xx | ST ES0546 | Rev 4 (2026-09-29) | 47 |
| STM32G0C1xx | ST ES0549 | Rev 4 (2026-09-29) | 58 |
| STM32G041xx | ST ES0488 | Rev 7 (2026-10-01) | 46 |
| STM32G030xx | ST ES0486 | Rev 7 (2026-10-01) | 41 |
| STM32G050xx | ST ES0544 | Rev 4 (2026-10-05) | 40 |
| STM32C011x4, STM32C011x6 | ST ES0569 | Rev 4 (2023-06-22) | 28 |
| STM32C051x6, STM32C051x8 | ST ES0624 | Rev 1 (2024-12-12) | 24 |
| STM32C071x8, STM32C071xB | ST ES0618 | Rev 1 (2024-08-12) | 25 |
| STM32C031x4, STM32C031x6 | ST ES0568 | Rev 4 (2023-06-22) | 31 |
| STM32C551xC, STM32C551xE, STM32C552xC, STM32C552xE, STM32C562xE | ST ES0661 | Rev 1 (2026-02-05) | 23 |
| STM32C5A3xG, STM32C593xE, STM32C593xG, STM32C591xE, STM32C591xG | ST ES0677 | Rev 2 (2026-12-08) | 28 |
| STM32N645xx, STM32N647xx, STM32N655xx, STM32N657xx | ST ES0620 | Rev 5 (2026-08-07) | 71 |
| STM32G553xB, STM32G553xC, STM32G553xE, STM32G554xC, STM32G554xE, STM32G564xB, STM32G564xC, STM32G564xE | ST ES0656 | Rev 1 (2026-10-28) | 52 |
| STM32G563xE | ST ES0656 | Rev 1 (2026-10-28) | 52 |
| STM32G534xC, STM32G544x8, STM32G544xB, STM32G544xC | ST ES0657 | Rev 1 (2026-10-28) | 37 |
| STM32WBA62xG, STM32WBA62xI, STM32WBA63xG, STM32WBA63xI, STM32WBA64xG, STM32WBA64xI, STM32WBA65xG, STM32WBA65xI | ST ES0644 | Rev 4 (2026-06-23) | 37 |
| STM32WBA52xE, STM32WBA52xG, STM32WBA54xE, STM32WBA54xG, STM32WBA55xE, STM32WBA55xG | ST ES0592 | Rev 7 (2026-02-11) | 57 |
| STM32WBA50KG | ST ES0637 | Rev 3 (2025-06-23) | 26 |
| STM32WBA23KE, STM32WBA23CE, STM32WBA25HE, STM32WBA25CE | ST ES0673 | Rev 5 (2026-11-03) | 22 |
| STM32U3B5xG, STM32U3B5xI, STM32U3C5xI | ST ES0659 | Rev 2 (2026-09-28) | 61 |
| STM32U375xE, STM32U375xG, STM32U385xG | ST ES0626 | Rev 3 (2026-07-24) | 69 |
| STM32L552xC, STM32L552xE, STM32L562xE | ST ES0448 | Rev 9 (2023-09-12) | 98 |
| STM32WL55xC, STM32WL54xC | ST ES0500 | Rev 6 (2025-01-24) | 50 |
| STM32WLE5x8, STM32WLE5xB, STM32WLE5xC, STM32WLE4x8, STM32WLE4xB, STM32WLE4xC | ST ES0506 | Rev 5 (2023-03-17) | 45 |
| STM32WL3RK8, STM32WL3RKB | ST ES0660 | Rev 4 (2026-11-12) | 34 |
| STM32WL33C8, STM32WL33CB, STM32WL33CC | ST ES0612 | Rev 9 (2026-11-04) | 34 |
| STM32WL33K8, STM32WL33KB, STM32WL33KC | ST ES0612 | Rev 9 (2026-11-04) | 34 |
| STM32U073x8, STM32U073xB, STM32U073xC, STM32U083xC | ST ES0602 | Rev 3 (2024-02-13) | 26 |
| STM32U031x4, STM32U031x6, STM32U031x8 | ST ES0603 | Rev 2 (2024-02-13) | 21 |
| STM32G051xx | ST ES0545 | Rev 4 (2026-10-05) | 47 |
| STM32F030x4, STM32F030x6 | ST ES0219 | Rev 6 (2024-03-27) | 46 |
| STM32F030x8 | ST ES0219 | Rev 6 (2024-03-27) | 45 |
| STM32F030xC | ST ES0219 | Rev 6 (2024-03-27) | 37 |
| STM32F070x6 | ST ES0291 | Rev 4 (2020-12-03) | 42 |
| STM32F070xB | ST ES0291 | Rev 4 (2020-12-03) | 45 |
| STM32F031x4, STM32F031x6 | ST ES0236 | Rev 5 (2020-11-27) | 51 |
| STM32F051x4, STM32F051x6, STM32F051x8 | ST ES0202 | Rev 6 (2020-11-27) | 55 |
| STM32F042x4, STM32F042x6 | ST ES0243 | Rev 4 (2020-12-01) | 47 |
| STM32F091xB, STM32F091xC | ST ES0282 | Rev 4 (2020-12-02) | 44 |
| STM32F071x8, STM32F071xB | ST ES0234 | Rev 5 (2020-11-27) | 53 |
| STM32F072x8, STM32F072xB | ST ES0223 | Rev 6 (2020-10-12) | 59 |
| STM32F038x6 | ST ES0265 | Rev 5 (2020-10-07) | 50 |
| STM32F048x6 | ST ES0264 | Rev 4 (2020-10-15) | 45 |
| STM32F058x8 | ST ES0263 | Rev 4 (2020-10-15) | 54 |
| STM32F078xB | ST ES0262 | Rev 4 (2020-10-12) | 53 |
| STM32F098xC | ST ES0283 | Rev 4 (2020-10-09) | 43 |
| STM32H503xB | ST ES0561 | Rev 6 (2026-04-03) | 57 |
| STM32H562xx, STM32H563xx, STM32H573xx | ST ES0565 | Rev 9 (2026-11-02) | 110 |
| STM32H523xx, STM32H533xx | ST ES0621 | Rev 3 (2026-01-05) | 84 |
| STM32H543xx, STM32H553xx | ST ES0683 | Rev 1 (2026-06-26) | 45 |
| STM32H5Exxx, STM32H5Fxxx | ST ES0639 | Rev 1 (2026-02-19) | 51 |
| STM32G431xx | ST ES0431 | Rev 10 (2026-11-02) | 62 |
| STM32G474xx | ST ES0430 | Rev 10 (2026-11-02) | 73 |
| STM32G491xx, STM32G4A1xx | ST ES0523 | Rev 7 (2026-11-02) | 57 |
| STM32U575xx, STM32U585xx | ST ES0499 | Rev 12 (2026-06-24) | 99 |
| STM32U535xx, STM32U545xx | ST ES0587 | Rev 6 (2026-07-01) | 60 |
| STM32U595xx, STM32U599xx, STM32U5A5xx, STM32U5A9xx | ST ES0553 | Rev 6 (2026-06-30) | 78 |
| STM32U5Fxxx, STM32U5Gxxx | ST ES0595 | Rev 4 (2026-07-01) | 74 |
| STM32L476xx, STM32L486xx | ST ES0250 | Rev 13 (2025-05-26) | 132 |
| STM32L431xx, STM32L432xx, STM32L433xx, STM32L442xx, STM32L443xx | ST ES0318 | Rev 11 (2024-12-06) | 86 |
| STM32L412xx, STM32L422xB | ST ES0456 | Rev 6 (2024-11-22) | 71 |
| STM32L451xx, STM32L452xx, STM32L462xx | ST ES0387 | Rev 11 (2024-12-06) | 81 |
| STM32L496xx, STM32L4A6xx | ST ES0335 | Rev 19 (2024-12-09) | 86 |
| STM32L4Rxxx, STM32L4Sxxx | ST ES0393 | Rev 10 (2022-03-11) | 97 |
| STM32L4P5xx, STM32L4Q5xx | ST ES0510 | Rev 4 (2023-05-09) | 71 |
| STM32H742xI, STM32H742xG, STM32H743xI, STM32H743xG, STM32H750xB, STM32H753xI | ST ES0392 | Rev 16 (2026-10-30) | 158 |
| STM32H745xI, STM32H745xG, STM32H755xI, STM32H747xI, STM32H747xG, STM32H757xI | ST ES0445 | Rev 7 (2026-10-30) | 116 |
| STM32H723xx, STM32H733xx, STM32H725xx, STM32H735xx, STM32H730xx | ST ES0491 | Rev 9 (2024-06-17) | 98 |
| STM32H7A3xI, STM32H7A3xG, STM32H7B0xB, STM32H7B3xI | ST ES0478 | Rev 12 (2025-07-03) | 63 |
| STM32H7R3xx, STM32H7R7xx, STM32H7S3xx, STM32H7S7xx | ST ES0596 | Rev 10 (2026-05-21) | 98 |
| STM32H7P4xx, STM32H7P5xx | ST ES0678 | Rev 1 (2026-10-23) | 35 |
| STM32F101x8, STM32F101xB, STM32F103x8, STM32F103xB | ST ES096 | Rev 15 (2022-03-30) | 59 |
| STM32F102x8, STM32F102xB | ST ES096 | Rev 15 (2022-03-30) | 59 |
| STM32F101xC, STM32F101xD, STM32F101xE, STM32F103xC, STM32F103xD, STM32F103xE | ST ES0340 | Rev 17 (2022-06-28) | 76 |
| STM32F105xx, STM32F107xx | ST ES022 | Rev 11 (2022-06-30) | 68 |
| STM32F100xC, STM32F100xD, STM32F100xE | ST ES0136 | Rev 7 (2022-08-19) | 53 |
| STM32F101xF, STM32F101xG, STM32F103xF, STM32F103xG | ST ES0346 | Rev 7 (2022-07-22) | 67 |
| STM32F205xx, STM32F207xx, STM32F215xx, STM32F217xx | ST ES0005 | Rev 12 (2026-07-22) | 68 |
| STM32F101x4, STM32F101x6, STM32F102x4, STM32F102x6, STM32F103x4, STM32F103x6 | ST ES0348 | Rev 10 (2022-06-20) | 54 |
| STM32F303xB, STM32F303xC | ST ES0204 | Rev 11 (2022-03-24) | 37 |
| STM32F302xB, STM32F302xC | ST ES0231 | Rev 6 (2022-03-24) | 36 |
| STM32F302x6, STM32F302x8 | ST ES0247 | Rev 8 (2019-02-28) | 39 |
| STM32F334x4, STM32F334x6, STM32F334x8 | ST ES0258 | Rev 8 (2021-08-26) | 30 |
| STM32F303x6, STM32F303x8 | ST ES0246 | Rev 8 (2021-08-26) | 30 |
| STM32F303xD, STM32F303xE | ST ES0261 | Rev 5 (2018-12-18) | 29 |
| STM32F373x8, STM32F373xB, STM32F373xC | ST ES0189 | Rev 6 (2016-12-07) | 31 |
| STM32F378xC | ST ES0230 | Rev 4 (2016-12-08) | 30 |
| STM32F358xC | ST ES0232 | Rev 6 (2022-03-24) | 37 |
| STM32F328C8 | ST ES0260 | Rev 9 (2021-08-26) | 29 |
| STM32F301x6, STM32F301x8 | ST ES0237 | Rev 8 (2019-02-28) | 39 |
| STM32F302xD, STM32F302xE | ST ES0284 | Rev 5 (2018-12-17) | 27 |
| STM32F398VE | ST ES0297 | Rev 5 (2018-12-17) | 29 |
| STM32F765xx, STM32F767xx, STM32F768Ax, STM32F769xx, STM32F777xx, STM32F778Ax, STM32F779xx | ST ES0334 | Rev 9 (2022-12-14) | 65 |
| STM32F745xx, STM32F746xx, STM32F756xx, STM32F750x8 | ST ES0290 | Rev 7 (2019-07-18) | 36 |
| STM32F722xx, STM32F723xx, STM32F732xx, STM32F733xx, STM32F730x8 | ST ES0360 | Rev 5 (2020-02-05) | 26 |
| STM32WB55Cx, STM32WB55Rx, STM32WB55Vx | ST ES0394 | Rev 18 (2026-04-23) | 75 |
| STM32WB35Cx | ST ES0394 | Rev 18 (2026-04-23) | 67 |
| STM32WB15CC | ST ES0557 | Rev 10 (2026-05-04) | 58 |
| STM32WB10CC | ST ES0556 | Rev 7 (2025-11-05) | 54 |
| STM32WB05KN, STM32WB05TN | ST ES0633 | Rev 3 (2026-08-10) | 5 |
| STM32WB05KZ, STM32WB05TZ | ST ES0631 | Rev 3 (2026-08-12) | 5 |
| STM32WB09KE, STM32WB09TE | ST ES0584 | Rev 3 (2026-08-10) | 5 |
| STM32WB06KC, STM32WB06CC, STM32WB07KC, STM32WB07CC | ST ES0632 | Rev 3 (2026-08-12) | 9 |
| STM32L071xx, STM32L072xx, STM32L073xx, STM32L081xx, STM32L082xx, STM32L083xx | ST ES0292 | Rev 8 (2024-08-12) | 69 |
| STM32L031xx, STM32L041xx | ST ES0322 | Rev 5 (2024-08-01) | 60 |
| STM32L011xx | ST ES0332 | Rev 6 (2024-08-01) | 46 |
| STM32L021xx | ST ES0332 | Rev 6 (2024-08-01) | 43 |
| STM32L051xx, STM32L052xx, STM32L053xx, STM32L062xx, STM32L063xx | ST ES0251 | Rev 6 (2024-08-12) | 72 |
| STM32L151x6, STM32L151x8, STM32L151xB, STM32L152x6, STM32L152x8, STM32L152xB | ST ES0125 | Rev 16 (2024-08-12) | 71 |
| STM32L151QC, STM32L151ZC, STM32L152QC, STM32L152ZC, STM32L151QD, STM32L151RD, STM32L151VD, STM32L151ZD, STM32L152QD, STM32L152RD, STM32L152VD, STM32L152ZD, STM32L151RC-A, STM32L151VC-A, STM32L152RC-A, STM32L152VC-A, STM32L162QC, STM32L162ZC, STM32L162QD, STM32L162RD, STM32L162VD, STM32L162ZD, STM32L162RC-A, STM32L162VC-A | ST ES0240 | Rev 6 (2024-08-12) | 75 |
| STM32L151CC, STM32L151RC, STM32L151UC, STM32L151VC, STM32L152CC, STM32L152RC, STM32L152UC, STM32L152VC, STM32L162RC, STM32L162VC | ST ES0241 | Rev 6 (2024-08-02) | 66 |
| STM32L151QE, STM32L151RE, STM32L151VE, STM32L151ZE, STM32L152QE, STM32L152RE, STM32L152VE, STM32L152ZE, STM32L151VD-X, STM32L152VD-X, STM32L162RE, STM32L162VE, STM32L162ZE, STM32L162VD-X | ST ES0242 | Rev 7 (2024-08-12) | 62 |
| STM32L100C6, STM32L100R8, STM32L100RB | ST ES0578 | Rev 1 (2022-03-29) | 61 |
| STM32L100RC | ST ES0578 | Rev 1 (2022-03-29) | 57 |
| STM32L100C6-A, STM32L100R8-A, STM32L100RB-A | ST ES0578 | Rev 1 (2022-03-29) | 54 |
| STM32L151x6-A, STM32L151x8-A, STM32L151xB-A, STM32L152x6-A, STM32L152x8-A, STM32L152xB-A | ST ES0224 | Rev 10 (2024-08-12) | 59 |

</details>

Notes:

- On STM32F405/407/415/417 two pairs of revisions share a REV_ID (ES0182 Table 2): Y
  and 4 read 0x100F, 5 and 6 read 0x101F. The data lists the same errata for
  each pair, so a lookup by one of these REV_IDs answers for both and says so;
  the package marking tells the revisions apart.
- STM32F412, STM32F413/F423, STM32F469/F479 and STM32F410 also have revisions
  that share a REV_ID (merged cells in Table 2). ES0325 Table 3 has a column
  for revision Z of STM32F410 that its Table 2 does not list, so that map has
  no REV_ID for Z and marks `revisions` unverified.
- STM32F415xx/STM32F417xx (the crypto variants) share the ES0182 records and
  revision map with STM32F405xx/STM32F407xx; as on F405, Ethernet errata are
  left out for STM32F415xx, which has no Ethernet MAC (datasheet DS8597).

### Texas Instruments

185 chip groups, 8,041 records from 188 documents.

<details>
<summary>All 185 Texas Instruments chip groups</summary>

| Chips | Source document | Revision (date) | Records |
| --- | --- | --- | --- |
| MSPM0G3x0x, MSPM0G1x0x | TI SLAZ742 | Rev H (2026-08-31) | 87 |
| MSPM0L110x, MSPM0L1303, MSPM0L1304, MSPM0L1305, MSPM0L1306, MSPM0L13xx | TI SLAZ741 | Rev E (2026-07-30) | 80 |
| MSPM0L1304-Q1, MSPM0L1305-Q1, MSPM0L1306-Q1, MSPM0L130x-Q1 | TI SLAZ754 | Rev B (2025-08) | 56 |
| MSPM0C110x, MSPS003Fx | TI SLAZ753 | Rev D (2026-07-30) | 55 |
| MSPM0C1105, MSPM0C1106 | TI SLAZ761 | Rev D (2026-11) | 52 |
| MSPM0G351x, MSPM0G151x, MSPM0G3529 | TI SLAZ758 | Rev E (2026-07-28) | 71 |
| MSPM0H3215, MSPM0H3216 | TI SLAZ763 | Rev B (2026-02-28) | 41 |
| MSPM0L222x, MSPM0L122x | TI SLAZ755 | Rev D (2026-07-30) | 75 |
| MSPM0L111x | TI SLAZ759 | Rev B (2026-07-31) | 59 |
| MSPM0L112x, MSPM0L211x | TI SLAZ766 | Rev A (2026-08-18) | 43 |
| MSPM0G321x, MSPM0G320x, MSPM0G121x, MSPM0G120x | TI SLAZ771 | Rev A (2026-10-05) | 50 |
| MSPM0G322x, MSPM0G122x | TI SLAZ796 | Rev - (first edition, 2026-12) | 38 |
| MSPM0G511x, MSPM0G5187 | TI SLVSJM6 | Rev A (2026-09) | 67 |
| MSP430G2553 | TI SLAZ440 | Rev K (2021-05-17) | 20 |
| MSP430G2001 | TI SLAZ399 | Rev H (2021-05-17) | 12 |
| MSP430G2101 | TI SLAZ400 | Rev H (2021-05-17) | 12 |
| MSP430G2111 | TI SLAZ402 | Rev H (2021-05-17) | 12 |
| MSP430G2201 | TI SLAZ410 | Rev H (2021-05-17) | 12 |
| MSP430G2211 | TI SLAZ413 | Rev H (2021-05-17) | 14 |
| MSP430G2212 | TI SLAZ414 | Rev J (2021-05-17) | 12 |
| MSP430G2232 | TI SLAZ418 | Rev J (2021-05-17) | 12 |
| MSP430G2231 | TI SLAZ417 | Rev I (2021-05-17) | 14 |
| MSP430G2131 | TI SLAZ406 | Rev I (2021-05-17) | 14 |
| MSP430G2121 | TI SLAZ405 | Rev I (2021-05-17) | 14 |
| MSP430G2102 | TI SLAZ401 | Rev J (2021-05-17) | 12 |
| MSP430G2112 | TI SLAZ403 | Rev J (2021-05-17) | 12 |
| MSP430G2152 | TI SLAZ408 | Rev J (2021-05-17) | 12 |
| MSP430G2202 | TI SLAZ411 | Rev J (2021-05-17) | 12 |
| MSP430G2252 | TI SLAZ420 | Rev J (2021-05-17) | 12 |
| MSP430G2302 | TI SLAZ422 | Rev J (2021-05-17) | 12 |
| MSP430G2332 | TI SLAZ426 | Rev J (2021-05-17) | 12 |
| MSP430G2352 | TI SLAZ428 | Rev J (2021-05-17) | 12 |
| MSP430G2153 | TI SLAZ409 | Rev K (2021-05-17) | 20 |
| MSP430G2203 | TI SLAZ412 | Rev K (2021-05-17) | 20 |
| MSP430G2233 | TI SLAZ419 | Rev K (2021-05-17) | 20 |
| MSP430G2253 | TI SLAZ421 | Rev K (2021-05-17) | 20 |
| MSP430G2303 | TI SLAZ423 | Rev K (2021-05-17) | 20 |
| MSP430G2333 | TI SLAZ427 | Rev K (2021-05-17) | 20 |
| MSP430G2353 | TI SLAZ429 | Rev K (2021-05-17) | 20 |
| MSP430G2213 | TI SLAZ415 | Rev K (2021-05-17) | 20 |
| MSP430G2313 | TI SLAZ425 | Rev K (2021-05-17) | 20 |
| MSP430G2403 | TI SLAZ431 | Rev K (2021-05-17) | 20 |
| MSP430G2413 | TI SLAZ433 | Rev K (2021-05-17) | 20 |
| MSP430G2433 | TI SLAZ435 | Rev K (2021-05-17) | 20 |
| MSP430G2453 | TI SLAZ437 | Rev K (2021-05-17) | 20 |
| MSP430G2513 | TI SLAZ438 | Rev K (2021-05-17) | 20 |
| MSP430G2533 | TI SLAZ439 | Rev K (2021-05-17) | 20 |
| TM4C123x | TI SPMZ849 and SPMZ637 (Arm Cortex-M4F notice) | Rev F (2016-04-30) and Rev 3.0 (2011-01-14) | 75 |
| TM4C129x | TI SPMZ850 and SPMZ637 (Arm Cortex-M4F notice) | Rev G (2017-03) and Rev 3.0 (2011-01-14) | 85 |
| RM48x | TI SPNZ196 (silicon C) and SPNZ223 (silicon D) | Rev G and Rev B (2016-05) | 97 |
| TMS570LS12x, TMS570LS11x | TI SPNZ199 (silicon B) and SPNZ218 (silicon C) | Rev F and Rev C (2016-05) | 93 |
| TMS320F28379D, TMS320F28379D-Q1, TMS320F28378D, TMS320F28377D, TMS320F28377D-Q1, TMS320F28376D, TMS320F28375D, TMS320F28374D | TI SPRZ412 | Rev N (2024-05-15) | 59 |
| TMS320F280049, TMS320F280049-Q1, TMS320F280049C, TMS320F280049C-Q1, TMS320F280048-Q1, TMS320F280048C-Q1, TMS320F280045, TMS320F280041, TMS320F280041-Q1, TMS320F280041C, TMS320F280041C-Q1, TMS320F280040-Q1, TMS320F280040C-Q1 | TI SPRZ439 | Rev I (2026-08-31) | 44 |
| CC1352R | TI SWRZ077 | Rev C (2020-12-02) | 20 |
| CC2652R | TI SWRZ080 | Rev D (2023-06-12) | 20 |
| CC2640R2F | TI SWRZ085 | Rev A (2020-01) | 9 |
| AM13E23019, AM13E23018, AM13E23017 | TI SLAZ778 | Rev A (2026-11-13) | 24 |
| MSP430FR2355 | TI SLAZ695 | Rev J (2021-08-27) | 13 |
| MSP430FR2676 | TI SLAZ724 | Rev B (2021-08-27) | 9 |
| MSP430FR2675 | TI SLAZ725 | Rev B (2021-08-27) | 9 |
| MSP430FR2673 | TI SLAZ735 | Rev B (2021-08-27) | 9 |
| MSP430FR2672 | TI SLAZ736 | Rev B (2021-08-27) | 9 |
| MSP430FR2476 | TI SLAZ726 | Rev B (2021-08-27) | 9 |
| MSP430FR2475 | TI SLAZ727 | Rev B (2021-08-27) | 9 |
| MSP430FR2353 | TI SLAZ696 | Rev H (2021-08-27) | 13 |
| MSP430FR2155 | TI SLAZ722 | Rev H (2021-08-27) | 13 |
| MSP430FR2153 | TI SLAZ723 | Rev H (2021-08-27) | 13 |
| MSP430FR2433 | TI SLAZ664 | Rev S (2021-05-19) | 18 |
| MSP430FR2533 | TI SLAZ661 | Rev T (2021-05-19) | 18 |
| MSP430FR2532 | TI SLAZ663 | Rev T (2021-05-19) | 18 |
| MSP430FR2633 | TI SLAZ660 | Rev S (2021-05-19) | 18 |
| MSP430FR2632 | TI SLAZ662 | Rev S (2021-05-19) | 18 |
| MSP430FR2522 | TI SLAZ705 | Rev H (2021-05-17) | 12 |
| MSP430FR2512 | TI SLAZ708 | Rev H (2021-05-17) | 12 |
| MSP430FR2422 | TI SLAZ706 | Rev H (2021-05-17) | 12 |
| MSP430FR2311 | TI SLAZ679 | Rev R (2021-08-27) | 16 |
| MSP430FR2111 | TI SLAZ687 | Rev Q (2021-08-27) | 15 |
| MSP430FR4133 | TI SLAZ550 | Rev AA (2021-05-11) | 24 |
| MSP430FR2310 | TI SLAZ678 | Rev R (2021-08-27) | 16 |
| MSP430FR2110 | TI SLAZ688 | Rev P (2021-08-27) | 15 |
| MSP430FR2100 | TI SLAZ703 | Rev M (2021-08-27) | 15 |
| MSP430FR2000 | TI SLAZ704 | Rev M (2021-08-27) | 13 |
| MSP430FR4132 | TI SLAZ551 | Rev W (2021-05-11) | 24 |
| MSP430FR4131 | TI SLAZ552 | Rev W (2021-05-11) | 24 |
| MSP430FR5994 | TI SLAZ681 | Rev O (2021-08-25) | 20 |
| MSP430F5529 | TI SLAZ314 | Rev AD (2021-05-19) | 85 |
| MSP430F5519 | TI SLAZ306 | Rev AC (2021-05-19) | 80 |
| MSP430F5521 | TI SLAZ307 | Rev AD (2021-05-19) | 85 |
| MSP430F5522 | TI SLAZ308 | Rev AD (2021-05-19) | 85 |
| MSP430F5524 | TI SLAZ309 | Rev AE (2021-05-19) | 85 |
| MSP430F5525 | TI SLAZ310 | Rev AD (2021-05-19) | 85 |
| MSP430F5526 | TI SLAZ311 | Rev AE (2021-05-19) | 85 |
| MSP430F5527 | TI SLAZ312 | Rev AD (2021-05-19) | 85 |
| MSP430F5528 | TI SLAZ313 | Rev AE (2021-05-19) | 85 |
| MSP430F5507 | TI SLAZ298 | Rev AC (2021-08-27) | 66 |
| MSP430F5508 | TI SLAZ299 | Rev AD (2021-08-27) | 67 |
| MSP430F5509 | TI SLAZ300 | Rev AD (2021-08-27) | 67 |
| MSP430F5510 | TI SLAZ301 | Rev AD (2021-08-27) | 67 |
| MSP430F5513 | TI SLAZ302 | Rev AC (2021-05-19) | 80 |
| MSP430F5514 | TI SLAZ303 | Rev AC (2021-05-19) | 80 |
| MSP430F5515 | TI SLAZ304 | Rev AC (2021-05-19) | 80 |
| MSP430F5517 | TI SLAZ305 | Rev AC (2021-05-19) | 80 |
| MSP430F5419A | TI SLAZ282 | Rev AC (2021-05-11) | 74 |
| MSP430F5436A | TI SLAZ286 | Rev AC (2021-05-11) | 74 |
| MSP430F5437A | TI SLAZ288 | Rev AC (2021-05-11) | 74 |
| MSP430F5438A, MSP430F5438A-EP | TI SLAZ290 | Rev AC (2021-05-11) | 74 |
| MSP430F5418 | TI SLAZ279 | Rev AA (2021-05-11) | 118 |
| MSP430F5419 | TI SLAZ281 | Rev AA (2021-05-11) | 118 |
| MSP430F5436 | TI SLAZ285 | Rev AA (2021-05-11) | 118 |
| MSP430F5437 | TI SLAZ287 | Rev AA (2021-05-11) | 118 |
| MSP430F5502 | TI SLAZ293 | Rev AC (2021-08-27) | 62 |
| MSP430F5503 | TI SLAZ294 | Rev AC (2021-08-27) | 62 |
| MSP430F5506 | TI SLAZ297 | Rev AC (2021-08-27) | 66 |
| MSP430F5257 | TI SLAZ534 | Rev U (2021-08-27) | 40 |
| MSP430F5254 | TI SLAZ537 | Rev U (2021-08-27) | 37 |
| MSP430F5237 | TI SLAZ543 | Rev T (2021-05-11) | 38 |
| MSP430F5259 | TI SLAZ532 | Rev U (2021-08-27) | 40 |
| MSP430F5255 | TI SLAZ536 | Rev U (2021-08-27) | 40 |
| MSP430F5253 | TI SLAZ538 | Rev U (2021-08-27) | 40 |
| MSP430F5258 | TI SLAZ533 | Rev U (2021-08-27) | 37 |
| MSP430F5256 | TI SLAZ535 | Rev U (2021-08-27) | 37 |
| MSP430F5252 | TI SLAZ539 | Rev U (2021-08-27) | 37 |
| MSP430F5239 | TI SLAZ544 | Rev T (2021-05-11) | 38 |
| MSP430F5249 | TI SLAZ548 | Rev T (2021-05-11) | 41 |
| MSP430F5335 | TI SLAZ275 | Rev AB (2021-09-02) | 49 |
| MSP430F5637 | TI SLAZ322 | Rev AD (2021-09-02) | 54 |
| MSP430F5304 | TI SLAZ264 | Rev AB (2021-08-27) | 62 |
| MSP430F5308 | TI SLAZ265 | Rev AC (2021-08-27) | 63 |
| MSP430F5324 | TI SLAZ268 | Rev AB (2021-05-19) | 77 |
| MSP430F5325 | TI SLAZ269 | Rev AB (2021-05-19) | 77 |
| MSP430F5635 | TI SLAZ320 | Rev AC (2021-09-02) | 53 |
| MSP430F6438 | TI SLAZ327 | Rev AC (2021-09-02) | 52 |
| MSP430F5338 | TI SLAZ447 | Rev AB (2021-09-02) | 50 |
| MSP430FR59691 | TI SLAZ601 | Rev Z (2021-08-27) | 47 |
| MSP430F6779A | TI SLAZ597 | Rev V (2021-05-19) | 44 |
| MSP430FG437 | TI SLAZ363 | Rev L (2021-05-17) | 19 |
| MSP430FG438 | TI SLAZ364 | Rev L (2021-05-17) | 19 |
| MSP430FE425 | TI SLAZ354 | Rev J (2021-05-19) | 17 |
| MSP430F438 | TI SLAZ210 | Rev I (2021-05-17) | 18 |
| MSP430AFE251 | TI SLAZ112 | Rev I (2021-05-11) | 12 |
| MSP430FR5969, MSP430FR5969-SP | TI SLAZ473 | Rev AG (2021-08-27) | 47 |
| MSP430FR5947 | TI SLAZ463 | Rev Z (2021-08-27) | 47 |
| MSP430FR5948 | TI SLAZ464 | Rev Z (2021-08-27) | 47 |
| MSP430FR5949 | TI SLAZ465 | Rev Z (2021-08-27) | 47 |
| MSP430FR5957 | TI SLAZ467 | Rev Z (2021-08-27) | 47 |
| MSP430FR5959 | TI SLAZ469 | Rev Z (2021-08-27) | 47 |
| MSP430FR59471 | TI SLAZ602 | Rev Z (2021-08-27) | 47 |
| MSP430FR6989 | TI SLAZ517 | Rev AG (2021-08-27) | 47 |
| MSP430FR5847 | TI SLAZ451 | Rev Z (2021-08-27) | 46 |
| MSP430FR5848 | TI SLAZ452 | Rev Z (2021-08-27) | 46 |
| MSP430FR5849 | TI SLAZ453 | Rev Z (2021-08-27) | 46 |
| MSP430FR5858 | TI SLAZ456 | Rev Z (2021-08-27) | 46 |
| MSP430FR5859 | TI SLAZ457 | Rev Z (2021-08-27) | 46 |
| MSP430FR5868 | TI SLAZ460 | Rev Z (2021-08-27) | 46 |
| MSP430FR5869 | TI SLAZ461 | Rev Z (2021-08-27) | 46 |
| MSP430FR5857 | TI SLAZ455 | Rev Z (2021-08-27) | 46 |
| MSP430FR5867 | TI SLAZ459 | Rev Z (2021-08-27) | 46 |
| MSP430FR58471 | TI SLAZ604 | Rev Z (2021-08-27) | 46 |
| MSP430FR58671 | TI SLAZ603 | Rev Z (2021-08-27) | 46 |
| MSP430FR5889 | TI SLAZ527 | Rev AA (2021-08-27) | 46 |
| MSP430FR5888 | TI SLAZ528 | Rev AA (2021-08-27) | 46 |
| MSP430FR58891 | TI SLAZ529 | Rev AA (2021-08-27) | 46 |
| MSP430FR6887 | TI SLAZ522 | Rev AA (2021-08-27) | 46 |
| MSP430F5636 | TI SLAZ321 | Rev AD (2021-09-02) | 54 |
| MSP430F5638 | TI SLAZ323 | Rev AD (2021-09-02) | 54 |
| MSP430F6634 | TI SLAZ332 | Rev AC (2021-09-02) | 55 |
| MSP430F6635 | TI SLAZ333 | Rev AC (2021-09-02) | 55 |
| MSP430F6636 | TI SLAZ334 | Rev AD (2021-09-02) | 56 |
| MSP430F6637 | TI SLAZ335 | Rev AD (2021-09-02) | 56 |
| MSP430F6638 | TI SLAZ336 | Rev AD (2021-09-02) | 56 |
| MSP430F5333 | TI SLAZ274 | Rev AB (2021-09-02) | 49 |
| MSP430F5336 | TI SLAZ446 | Rev AB (2021-09-02) | 50 |
| MSP430F5340 | TI SLAZ276 | Rev AC (2021-05-19) | 76 |
| MSP430F5341 | TI SLAZ277 | Rev AC (2021-05-19) | 76 |
| MSP430F5342 | TI SLAZ278 | Rev AC (2021-05-19) | 76 |
| MSP430F5505 | TI SLAZ296 | Rev AC (2021-08-27) | 66 |
| MSP430F5504 | TI SLAZ295 | Rev AC (2021-08-27) | 66 |
| MSP430F5500 | TI SLAZ291 | Rev AC (2021-08-27) | 62 |
| MSP430F5632 | TI SLAZ317 | Rev AC (2021-09-02) | 50 |
| MSP430F5633 | TI SLAZ318 | Rev AC (2021-09-02) | 53 |
| MSP430F5634 | TI SLAZ319 | Rev AC (2021-09-02) | 53 |
| MSP430F6630 | TI SLAZ328 | Rev AC (2021-09-02) | 52 |
| MSP430F6631 | TI SLAZ329 | Rev AC (2021-09-02) | 52 |
| MSP430F6632 | TI SLAZ330 | Rev AC (2021-09-02) | 52 |
| MSP430F6633 | TI SLAZ331 | Rev AC (2021-09-02) | 55 |

</details>

Notes:

- MSPM0G3x0x and MSPM0G1x0x: the revision is `DEVICEID.VERSION` (1, 2, 3 for
  B, C, D). The affected revisions of SYSPLL_ERR_01 and PMCU_ERR_06 are
  marked unverified; see [`importers/ti/README.md`](importers/ti/README.md).
- MSPM0L110x and MSPM0L13xx: revisions C and D both read 1 in the factory
  constants (SLAZ741E Table 6-1), so that value alone is refused as
  ambiguous; the package marking tells them apart.
- MSPM0L130x-Q1 (SLAZ754): revisions C and D both read 1 (SLAZ754B Table
  5-1), as on SLAZ741. A lookup for a -Q1 part such as MSPM0L1306-Q1 finds
  this group; a bare MSPM0L1306 finds SLAZ741. The sheet prints COMP_ERR_02
  as "COMP_EER_02" in its table, so that record's revisions are unverified.
- MSPM0C1105 and MSPM0C1106 (SLAZ761, which also covers their -Q1 parts):
  only revision B. The SLAZ753 map excludes these two part numbers.
- MSPM0G351x, MSPM0G151x and MSPM0G3529: revisions A (prototypes) and C both
  read 0 (SLAZ758E Table 5-1), so 0 alone is refused as ambiguous.
- MSPM0H3215 and MSPM0H3216: SLAZ763 lists only revision A and does not cover
  the -Q1 parts, so a lookup for MSPM0H3216-Q1 finds no chip.
- MSPM0L111x: revisions A and B both read 0x0 (SLAZ759B section 5), so that
  value alone is refused as ambiguous; every advisory affects both anyway.
- MSPM0L112x and MSPM0L211x: SLAZ766 lists only revision A. Its literature
  number is SLAZ766A while its revision history calls the August 2026 change
  "Revision B"; the data cites SLAZ766A, as TI's site does.
- MSPM0G321x, MSPM0G320x, MSPM0G121x and MSPM0G120x: revisions A (prototypes)
  and B both read 0 (SLAZ771A Table 6-1), so 0 alone is refused as ambiguous.
  Nine advisories the sheet says no longer affect the device are recorded
  for A only, and SYSOSC_ERR_01 and SYSOSC_ERR_04 for A and B; all eleven have
  revisions marked unverified.
- MSPM0G322x and MSPM0G122x (SLAZ796, first edition, also covering the -Q1
  parts): only revision A, which reads 0.
- MSPM0G511x and MSPM0G5187 (SLVSJM6A): the advisory table calls the
  revisions B (prototype) and C, while Table 5-1 calls them A and B; the data
  follows the advisory table and the map's revisions are unverified. Both
  read 0, so 0 alone is refused as ambiguous. BSL_ERR_02, SYSPLL_ERR_01 and
  USB_ERR_03 affect B only.
- MSP430G2553: the revision is the letter on the package marking (SLAZ440K
  section 5); the device has no memory-mapped hardware revision. SLAZ440 covers
  the G2553 only, so other MSP430G2xx parts find no chip.
- TM4C123x: the revision is read from DID0 MAJOR and MINOR (SPMZ849F Table 1);
  give it as `1.1` (revision 6) or `1.2` (revision 7). Revisions 1 to 5 are not
  covered. The Cortex-M4F core errata come from ARM's notice (SPMZ637), which
  gives core revisions (r0p0, r0p1), not TM4C ones; they are listed for every
  TM4C123x and TM4C129x revision with revisions marked unverified, and 740454
  applies only to an r0p0 core.
- TM4C129x: the revision is read from DID0 MAJOR and MINOR (SPMZ850G Table 1);
  give it as `0.0`, `0.1` or `0.2` (revisions 1, 2 and 3). The sheet prints
  only "Revised March 2017", so its date is stored as `2017-03` (schema 0.4).
- RM48x: TI publishes one sheet per silicon revision, SPNZ196G for C and
  SPNZ223B for D; each advisory gets a record per sheet that lists it, so
  silicon D shows the 46 errata still open and the five fixed in D (SPNZ223B
  Table 1) are recorded for C only. The revision is the device revision code
  on the package marking, which the sheets show only in example pictures, so
  give `C` or `D` by name. Both sheets print "Revised May 2016" (`2016-05`).
- TMS570LS12x/11x: as for RM48x, one sheet per silicon revision (SPNZ199F
  for B, SPNZ218C for C; 44 errata still open on C). The revision is the
  letter after the device number in the marked part number (TMS570LS1227B is
  silicon B), so give `B` or `C`. FlexRay (ERAY) and FlexRay Transfer Unit
  (FTU) errata use the `flexray` peripheral.
- TMS320F2837xD: the revision is the REVID register at 0x5D00C (SPRZ412N
  Table 2-1). Revisions 0 and A both read `0x0000`, so that value is refused
  as ambiguous; give the revision name from the package marking instead.
- TMS320F28004x: the revision is the REVID register at 0x5D00C (SPRZ439I
  Table 2-1); there is no revision C. Some early TMX revision A parts read
  the revision 0 value, so on those give the revision from the package
  marking.
- CC1352R and CC2652R: the errata give no register for the revision, only
  the device revision code in the package marking (E, and F for CC2652R), so
  give that letter. CC2652RB, CC2652R7 and CC2652RSIP are other devices and
  are not covered by the CC2652R data.
- AM13E230x: the revision is USERID.MAJORREV at 0x60111008 (SLAZ778A
  Table 2-1): `0` for revision 0 (TMX) and `1` for revision A (TMS).
- MSP430FR2355: SLAZ695 lists only revision B (TLV hardware revision `0x20`).
  Its date is the end of the revision history range (August 27, 2021) while
  the page footers say "Revised September 2021".
- MSP430FR5994: SLAZ681 lists only revision C (TLV hardware revision `0x21`).
  ADC67 (wrong temperature calibration data in TLV) only affects lots with
  trace code 87XXXXX or lower; the record cannot tell lots apart.
- MSP430F5529: SLAZ314 covers silicon revisions C to K (TLV hardware revision
  `0x12` to `0x19`, no J). `fixed_in_revision` is the revision after the last
  one an advisory marks. Some advisories also depend on the lot trace code
  (ADC29, PMM17) or only apply to other family members (PORT24 on
  MSP430F534x, SYS14 on MSP430F53xx); the records say so but cannot check it.
- MSP430F5519 and MSP430F5521 to MSP430F5528: one sheet per device (SLAZ306
  to SLAZ313), each with the same revisions C to K as SLAZ314 and the same
  caveats. These sheets were read from TI's HTML and PDF versions of each
  document (importers/ti/README.md).
- MSP430F5513, MSP430F5514, MSP430F5515 and MSP430F5517: one sheet each
  (SLAZ302 to SLAZ305) with the same 80 advisories and revisions C to K as
  SLAZ306.
- MSP430F5507, MSP430F5508, MSP430F5509 and MSP430F5510: one sheet each
  (SLAZ298 to SLAZ301, August 2021) for revisions C to F (TLV hardware
  revision `0x12` to `0x15`). These sheets word ADC42 and ADC69 with ADC12
  register names although the parts have an ADC10_A; the records follow the
  sheets.
- MSP430F5419A, MSP430F5436A, MSP430F5437A and MSP430F5438A (with
  MSP430F5438A-EP): one sheet each (SLAZ282, SLAZ286, SLAZ288, SLAZ290) for
  revisions B to H. These parts have no memory-mapped hardware revision, so
  the revision is the letter on the package marking. Several advisories mark
  revisions B to E and G but not F or H; the records list exactly the marked
  revisions.
- MSP430F5502, MSP430F5503 and MSP430F5506: one sheet each (SLAZ293,
  SLAZ294, SLAZ297) with the same revisions C to F as SLAZ301.
- MSP430F5237 (SLAZ543, revision C only, TLV `0x12`), MSP430F5254 and
  MSP430F5257 (SLAZ537, SLAZ534, revision B only, TLV `0x20`): a single
  revision each, so no advisory has a `fixed_in_revision`. MSP430F5252,
  MSP430F5256 and MSP430F5258 (SLAZ539, SLAZ535, SLAZ533) carry the SLAZ537
  table, MSP430F5253, MSP430F5255 and MSP430F5259 (SLAZ538, SLAZ536,
  SLAZ532) the SLAZ534 table, MSP430F5239 (SLAZ544) the SLAZ543 table, and
  MSP430F5249 (SLAZ548) the SLAZ543 table plus ADC39, ADC42 and ADC69.
- MSP430F5335 and MSP430F5637 (SLAZ275, SLAZ322): revisions D and E (TLV
  `0x22` and `0x23`).
- MSP430F5418, MSP430F5419, MSP430F5436 and MSP430F5437 (SLAZ279, SLAZ281,
  SLAZ285, SLAZ287): revisions N and L, which both read TLV hardware revision
  `0x10`, so a value read from the chip names both. The sheets list N before L
  and do not say which is newer; the maps take L as the older one and mark
  their revisions unverified, and the fixed revision of FLASH28 and SYS8 (N)
  is unverified.
- MSP430F5324 and MSP430F5325 (SLAZ268, SLAZ269): revisions C to K (TLV
  `0x12` to `0x19`), the same 77 advisories as each other. MSP430F5304 and
  MSP430F5308 (SLAZ264, SLAZ265): revisions C to F, as SLAZ301 without its
  USB advisories.
- MSP430F5338, MSP430F5635 and MSP430F6438 (SLAZ447, SLAZ320, SLAZ327):
  revisions D and E (TLV `0x22` and `0x23`), as SLAZ275 and SLAZ322.
- MSP430F5333 and MSP430F5336 (SLAZ274, SLAZ446): revisions D and E, the
  SLAZ275 and SLAZ447 tables. MSP430F5340, MSP430F5341 and MSP430F5342
  (SLAZ276 to SLAZ278): revisions C to K (TLV `0x12` to `0x19`), the SLAZ268
  advisories without LDO1. MSP430F5500, MSP430F5504 and MSP430F5505
  (SLAZ291, SLAZ295, SLAZ296): revisions C to F, the SLAZ293 and SLAZ297
  tables.
- MSP430F5636, MSP430F5638 and MSP430F6634 to MSP430F6638 (SLAZ321,
  SLAZ323, SLAZ332 to SLAZ336): revisions D and E (TLV `0x22` and `0x23`),
  the SLAZ322 advisories, plus LCDB5 and LCDB6 on the MSP430F663x parts and
  without DAC5 on the MSP430F6634 and MSP430F6635.
- MSP430F5632 to MSP430F5634 and MSP430F6630 to MSP430F6633 (SLAZ317 to
  SLAZ319, SLAZ328 to SLAZ331): revisions D and E (TLV `0x22` and `0x23`),
  the SLAZ322 advisories without DAC5, and also without the ADC advisories
  on the parts that have no ADC (MSP430F5632, MSP430F6630 to MSP430F6632);
  the MSP430F663x parts add LCDB5 and LCDB6.
- MSP430FR2353, MSP430FR2155 and MSP430FR2153 (SLAZ696, SLAZ722, SLAZ723):
  revision B only (TLV `0x20`), the 13 SLAZ695 advisories. MSP430FR2111
  (SLAZ687, revision B, TLV `0x11`) and MSP430FR4133 (SLAZ550, revision B,
  TLV `0x20`) list a single revision, so no advisory has a
  `fixed_in_revision`.
- MSP430FR2433 (SLAZ664): revisions A, B and C, where B and C both read TLV
  `0x11`. MSP430FR2311 (SLAZ679): revisions A and B, which both read TLV
  `0x10`. A value read from the chip names both revisions; the package
  marking tells them apart. BSL18 marks revision A only on both sheets.
- MSP430FR2310 (SLAZ678): as SLAZ679, revisions A and B both at TLV `0x10`.
  MSP430FR2110, MSP430FR2100 and MSP430FR2000 (SLAZ688, SLAZ703, SLAZ704):
  revision B only (TLV `0x11`), the SLAZ687 advisories (without ADC50 and
  ADC63 on the MSP430FR2000). MSP430FR4132 and MSP430FR4131 (SLAZ551,
  SLAZ552): revision B only (TLV `0x20`), the SLAZ550 advisories.
- MSP430FR2676, MSP430FR2675, MSP430FR2673, MSP430FR2672, MSP430FR2476 and
  MSP430FR2475 (SLAZ724 to SLAZ727, SLAZ735, SLAZ736): revision A only, read
  from the package marking; the devices have no memory-mapped hardware
  revision.
- MSP430FR2533, MSP430FR2532, MSP430FR2633 and MSP430FR2632 (SLAZ661,
  SLAZ663, SLAZ660, SLAZ662): as SLAZ664, revisions A to C with B and C both
  at TLV `0x11`. MSP430FR2522, MSP430FR2512 and MSP430FR2422 (SLAZ705,
  SLAZ708, SLAZ706): revision A only, read from the package marking.
- MSP430G2213, MSP430G2313, MSP430G2403, MSP430G2413, MSP430G2433,
  MSP430G2453, MSP430G2513 and MSP430G2533 (SLAZ415, SLAZ425, SLAZ431,
  SLAZ433, SLAZ435, SLAZ437 to SLAZ439): the 20 SLAZ440 advisories for
  revisions A, B and C, read from the package marking.
- MSP430G2153, MSP430G2203, MSP430G2233, MSP430G2253, MSP430G2303,
  MSP430G2333 and MSP430G2353 (SLAZ409, SLAZ412, SLAZ419, SLAZ421, SLAZ423,
  SLAZ427, SLAZ429): the 20 SLAZ440 advisories for revisions A, B and C,
  read from the package marking.
- MSP430G2102, MSP430G2112, MSP430G2152, MSP430G2202, MSP430G2252,
  MSP430G2302, MSP430G2332 and MSP430G2352 (SLAZ401, SLAZ403, SLAZ408,
  SLAZ411, SLAZ420, SLAZ422, SLAZ426, SLAZ428): 12 advisories for revisions
  A and B, read from the package marking.
- MSP430G2212 and MSP430G2232 (SLAZ414, SLAZ418): 12 advisories for
  revisions A and B. MSP430G2231, MSP430G2131 and MSP430G2121 (SLAZ417,
  SLAZ406, SLAZ405): 14 advisories for revisions D to G, XOSC8 on D only.
  All read from the package marking.
- MSP430G2001, MSP430G2101, MSP430G2111, MSP430G2201 and MSP430G2211
  (SLAZ399, SLAZ400, SLAZ402, SLAZ410, SLAZ413): revisions D to G from the
  package marking, XOSC8 on D only.
- MSP430FR59691 (SLAZ601): revisions F, G and H (TLV `0x30`, `0x31`,
  `0x40`). ADC67 (temperature sensor calibration) depends on the lot trace
  code, which the records say but cannot check.
- MSP430FR5969 (with MSP430FR5969-SP), MSP430FR5947, MSP430FR59471,
  MSP430FR5948, MSP430FR5949, MSP430FR5957 and MSP430FR5959 (SLAZ473,
  SLAZ463, SLAZ602, SLAZ464, SLAZ465, SLAZ467, SLAZ469): the same 47
  advisories and revisions as SLAZ601. The sheets list the ADC12_B
  advisories for every part; the records follow the sheets. The
  MSP430FR5958, MSP430FR5967 and MSP430FR5968 sheets are not included yet.
- MSP430FR5847, MSP430FR5848, MSP430FR5849, MSP430FR5858, MSP430FR5859,
  MSP430FR5868 and MSP430FR5869 (SLAZ451, SLAZ452, SLAZ453, SLAZ456,
  SLAZ457, SLAZ460, SLAZ461), and MSP430FR5857, MSP430FR5867,
  MSP430FR58471 and MSP430FR58671 (SLAZ455, SLAZ459, SLAZ604, SLAZ603): the
  SLAZ601 advisories and revisions without AES1.
- MSP430FR6989 (SLAZ517): revisions C, D and E (TLV `0x21`, `0x22`,
  `0x30`). PMM24 and EEM29 mark revision C only and PMM27 revisions C and D.
  MSP430FR5888, MSP430FR5889, MSP430FR58891 and MSP430FR6887 (SLAZ528,
  SLAZ527, SLAZ529, SLAZ522, Rev AA): the SLAZ517 advisories and revisions
  without AES1. The MSP430FR6889 sheet is not included yet.
- MSP430F6779A (SLAZ597): revisions B and C (TLV `0x10` and `0x12`). As in
  other sheets, ADC42 and ADC69 use ADC12 register names; the records follow
  the sheet.
- MSP430FG437, MSP430FG438, MSP430F438, MSP430FE425 and MSP430AFE251
  (SLAZ363, SLAZ364, SLAZ210, SLAZ354, SLAZ112): older parts with no
  memory-mapped hardware revision, so the revision is the letter on the
  package marking. XOSC5 is marked for revision E only and DAC4 and US14 for
  revision B only, as printed, and SLAZ354 MPY2 marks revisions E and H but
  not G. MSP430AFE251 has a
  single revision A, so no advisory has a `fixed_in_revision`.

### NXP

84 chip groups, 1,170 records from 85 documents. Reference-only records (see [Licensing](#licensing)).

<details>
<summary>All 84 NXP chip groups</summary>

| Chips | Source document | Revision (date) | Records |
| --- | --- | --- | --- |
| LPC55S6x | NXP ES_LPC55S6x (reference only) | Rev 2.8 (2023-12-19) | 35 |
| LPC55S06, LPC55S04, LPC5506, LPC5504, LPC5502 | NXP LPC55S0x_LPC550x_ES (reference only) | Rev 1.7 (2023-12-19) | 7 |
| LPC55S16, LPC55S14, LPC5516, LPC5514, LPC5512 | NXP LPC55S1x_LPC551x_ES (reference only) | Rev 2.0 (2023-12-19) | 13 |
| LPC55S28, LPC55S26, LPC5528, LPC5526 | NXP LPC55S2x_LPC552x_ES (reference only) | Rev 2.6 (2024-07-25) | 19 |
| LPC55S36, LPC55S34 | NXP LPC55S3x_ES (reference only) | Rev 1.1 (2024-07-18) | 6 |
| LPC5536, LPC5534 | NXP LPC553x_ES (reference only) | Rev 1.7 (2025-10-13) | 7 |
| MIMXRT117x | NXP IMXRT1170ACE (reference only) | Rev 1.6 (2024-10-24) | 31 |
| MIMXRT1061, MIMXRT1062 | NXP IMXRT1060CE_A and IMXRT1060CE_B (reference only) | Rev 1.3 (silicon A) and Rev 1.1 (silicon B), undated | 42 |
| LPC1769, LPC1768, LPC1767, LPC1766, LPC1765, LPC1764, LPC1763 | NXP ES_LPC176X (reference only) | Rev 10.6 (2022-01-11) | 18 |
| LPC1788, LPC1787, LPC1786, LPC1785, LPC1778, LPC1777, LPC1776, LPC1774 | NXP ES_LPC177X_8X (reference only) | Rev 4.2 (2022-01-11) | 16 |
| LPC4370, LPC4350, LPC4330, LPC4320, LPC4310 | NXP ES_LPC43X0 (reference only) | Rev 7.2 (2023-02-07) | 28 |
| LPC1850, LPC1830, LPC1820, LPC1810 | NXP ES_LPC18X0 (reference only) | Rev 7.2 (2019-09-20) | 28 |
| LPC845, LPC844 | NXP ES_LPC84X (reference only) | Rev 1.3 (2019-11-05) | 1 |
| LPC804 | NXP ES_LPC804 (reference only) | Rev 1.3 (2019-12-12) | 2 |
| LPC1857, LPC1853, LPC1837, LPC1833, LPC1827, LPC1825, LPC1823, LPC1822, LPC1817, LPC1815, LPC1813, LPC1812 | NXP ES_LPC185X_3X_2X_1X_FLASH (reference only) | Rev 6.8 (2019-09-24) | 22 |
| LPC4357, LPC4353, LPC4337, LPC4333, LPC4327, LPC4325, LPC4323, LPC4322, LPC4317, LPC4315, LPC4313, LPC4312 | NXP ES_LPC435X_3X_2X_1X_FLASH (reference only) | Rev 6.8 (2019-09-24) | 22 |
| LPC4367 | NXP ES_LPC436X_FLASH (reference only) | Rev 2.3 (2019-09-24) | 13 |
| LPC43S70, LPC43S50, LPC43S30, LPC43S20 | NXP ES_LPC43SX0 (reference only) | Rev 1.8 (2019-09-20) | 24 |
| LPC802 | NXP ES_LPC802 (reference only) | Rev 1.5 (2019-09-25) | 2 |
| LPC810, LPC811, LPC812 | NXP ES_LPC81XM (reference only) | Rev 3.2 (2018-04-03) | 7 |
| LPC824, LPC822 | NXP ES_LPC82X (reference only) | Rev 1.4 (2022-04-13) | 6 |
| LPC834, LPC832 | NXP ES_LPC83X (reference only) | Rev 1.2 (2022-04-13) | 5 |
| LPC54102, LPC54101 | NXP ES_LPC5410X (reference only) | Rev 2.4 (2024-01-19) | 7 |
| LPC54114, LPC54113 | NXP ES_LPC5411X (reference only) | Rev 1.9 (2024-01-25) | 15 |
| LPC54018, LPC54016, LPC54005, LPC54S018, LPC54S016, LPC54S005 | NXP ES_LPC540XX_LPC54S0XX (reference only) | Rev 2.0 (2024-01-25) | 18 |
| LPC54018J2M, LPC54018J4M, LPC54S018J2M, LPC54S018J4M | NXP LPC54018JxM_LPC54S018JxM (reference only) | Rev 1.3 (2024-01-27) | 7 |
| LPC54605, LPC54606, LPC54607, LPC54608, LPC54616, LPC54618, LPC54628 | NXP ES_LPC546XX (reference only) | Rev 2.4 (2024-01-25) | 30 |
| LPC51U68 | NXP ES_LPC51U68 (reference only) | Rev 1.4 (2024-06-11) | 14 |
| MCXA174VLL, MCXA174VLH, MCXA174VLF, MCXA174VFM, MCXA173VLL, MCXA173VLH, MCXA173VLF, MCXA173VFM | NXP MCXA174VLL_0P25N (reference only) | Rev 1.1 (2026-04-29) | 9 |
| MCXA146VLH, MCXA145VLH, MCXA144VLH, MCXA155VFT, MCXA154VFT, MCXA146VFT, MCXA145VFT, MCXA144VFT, MCXA154VLL, MCXA154VMP, MCXA156VPJ, MCXA155VPJ, MCXA154VPJ, MCXA146VPJ, MCXA145VPJ, MCXA144VPJ, MCXA156VLH, MCXA156VFT, MCXA146VLL, MCXA146VMP, MCXA145VLL, MCXA145VMP, MCXA144VLL, MCXA144VMP, MCXA156VMP, MCXA155VLL, MCXA155VMP, MCXA155VLH, MCXA154VLH | NXP MCXA156VLL_0P29K (reference only) | Rev 3.0 (2026-11-11) | 15 |
| MCXN547VPBT, MCXN947VDFT, MCXN546VPBT, MCXN946VDFT, MCXN546VDFT, MCXN547VDFT, MCXN947VKLT, MCXN946VKLT, MCXN547VKLT, MCXN546VKLT, MCXN947VPBT, MCXN946VPBT | NXP MCXNx4x_1P02G (reference only) | Rev 2.0 (2025-01-23) | 33 |
| MK64FN1M0VMD12, MK64FN1M0VLQ12, MK64FN1M0VDC12, MK64FN1M0VLL12, MK64FN1M0CAJ12, MK64FX512VMD12, MK64FX512VLQ12, MK64FX512VDC12, MK64FX512VLL12, MK63FN1M0VMD12, MK63FN1M0VLQ12, MK24FN1M0VLQ12, MK24FN1M0VDC12, MK24FN1M0VLL12, MK24FN1M0CAJ12 | NXP Kinetis_K_1N83J (reference only) | Rev 1 (2017-09) | 34 |
| LPC1110, LPC1111FDH20, LPC1112FD20, LPC1112FDH20, LPC1112FDH28, LPC1114FDH28, LPC1114FN28 | NXP ES_LPC1110_11_12_14 (reference only) | Rev 2 (2013-01-16) | 5 |
| LPC1111, LPC1112, LPC1113, LPC1114, LPC1115 | NXP ES_LPC111X (reference only) | Rev 6.1 (2024-01-15) | 6 |
| LPC1112LV, LPC1114LV | NXP ES_LPC111XLV_LPC11XXLVUK (reference only) | Rev 2 (2013-01-17) | 1 |
| LPC1125, LPC1124 | NXP ES_LPC1125 (reference only) | Rev 1 (2015-02-11) | 5 |
| LPC11A02, LPC11A04, LPC11A11, LPC11A12, LPC11A13, LPC11A14 | NXP ES_LPC11AXX (reference only) | Rev 2 (2013-01-15) | 4 |
| LPC11C12, LPC11C14, LPC11C22, LPC11C24 | NXP ES_LPC11CXX (reference only) | Rev 4.1 (2016-02-23) | 6 |
| LPC11D14 | NXP ES_LPC11D14 (reference only) | Rev 2 (2013-01-17) | 5 |
| LPC11E11, LPC11E12, LPC11E13, LPC11E14 | NXP ES_LPC11E1X (reference only) | Rev 2 (2013-02-01) | 4 |
| LPC11E35, LPC11E36, LPC11E37 | NXP ES_LPC11E3X (reference only) | Rev 1.2 (2014-09-17) | 3 |
| LPC11E67, LPC11E68 | NXP ES_LPC11E6X (reference only) | Rev 1.2 (2024-01-19) | 2 |
| LPC11U12, LPC11U13, LPC11U14 | NXP ES_LPC11U1X (reference only) | Rev 3.1 (2013-09-30) | 8 |
| LPC11U23, LPC11U24 | NXP ES_LPC11U2X (reference only) | Rev 3.2 (2018-03-07) | 6 |
| LPC11U34, LPC11U35, LPC11U36, LPC11U37 | NXP ES_LPC11U3X (reference only) | Rev 3.2 (2018-03-07) | 6 |
| LPC11U66, LPC11U67, LPC11U68 | NXP ES_LPC11U6X (reference only) | Rev 1.5 (2024-01-19) | 7 |
| LPC1224, LPC1225, LPC1226, LPC1227 | NXP ES_LPC122X (reference only) | Rev 1.3 (2013-09-13) | 4 |
| LPC1311, LPC1313 | NXP ES_LPC1311_13 (reference only) | Rev 2.2 (2013-09-13) | 4 |
| LPC1315, LPC1316, LPC1317, LPC1345, LPC1346, LPC1347 | NXP ES_LPC131X_4X (reference only) | Rev 2.2 (2026-03-15) | 6 |
| LPC1342, LPC1343 | NXP ES_LPC134X (reference only) | Rev 6.2 (2013-09-13) | 8 |
| LPC1549, LPC1548, LPC1547, LPC1519, LPC1518, LPC1517 | NXP ES_LPC15XX (reference only) | Rev 2.4 (2018-03-07) | 7 |
| LPC1759, LPC1758, LPC1756, LPC1754, LPC1752, LPC1751 | NXP ES_LPC175X (reference only) | Rev 8.7 (2022-01-11) | 20 |
| LPC4088, LPC4078, LPC4076, LPC4074, LPC4072 | NXP ES_LPC407X_8X (reference only) | Rev 2.1 (2022-01-11) | 4 |
| LPC2141, LPC2142, LPC2144, LPC2146, LPC2148 | NXP ES_LPC214X (reference only) | Rev 2.1 (2012-11-30) | 15 |
| LPC2378, LPC2388 | NXP ES_LPC2378_88 (reference only) | Rev 6.1 (2012-07-01) | 25 |
| LPC2468 | NXP ES_LPC2468 (reference only) | Rev 11.1 (2012-07-01) | 24 |
| LPC2138 | NXP ES_LPC2138 (reference only) | Rev 2 (2011-03-01) | 19 |
| LPC3250 | NXP ES_LPC3250 (reference only) | Rev 9 (2011-06-01) | 12 |
| LPC2377 | NXP ES_LPC2377 (reference only) | Rev 6.1 (2012-07-01) | 10 |
| LPC2387 | NXP ES_LPC2387 (reference only) | Rev 7.1 (2012-07-01) | 25 |
| LPC2458 | NXP ES_LPC2458 (reference only) | Rev 6.1 (2012-07-01) | 9 |
| LPC2460 | NXP ES_LPC2460 (reference only) | Rev 9.1 (2012-07-01) | 11 |
| LPC2420 | NXP ES_LPC2420 (reference only) | Rev 7.1 (2012-07-01) | 8 |
| LPC3240 | NXP ES_LPC3240 (reference only) | Rev 9 (2011-06-01) | 11 |
| LPC3230 | NXP ES_LPC3230 (reference only) | Rev 9 (2011-06-01) | 11 |
| LPC2131 | NXP ES_LPC2131 (reference only) | Rev 2 (2011-03-01) | 19 |
| LPC2136 | NXP ES_LPC2136 (reference only) | Rev 2 (2011-03-01) | 19 |
| LPC2102 | NXP ES_LPC2102 (reference only) | Rev 2 (2011-03-01) | 11 |
| LPC2103 | NXP ES_LPC2103 (reference only) | Rev 2 (2011-03-01) | 11 |
| LPC2104 | NXP ES_LPC2104_2104_00 (reference only) | Rev 2.0 (2009-03-12) | 10 |
| LPC2210 | NXP ES_LPC2210 (reference only) | Rev 3 (2011-04-01) | 25 |
| LPC2220 | NXP ES_LPC2220 (reference only) | Rev 2 (2011-04-01) | 7 |
| LPC2132 | NXP ES_LPC2132 (reference only) | Rev 2 (2011-03-01) | 19 |
| LPC2114, LPC2124 | NXP ES_LPC2114_24_00 (reference only) | Rev 3 (2011-04-01) | 24 |
| LPC2194 | NXP ES_LPC2194_00 (reference only) | Rev 3 (2011-04-01) | 31 |
| LPC2364, LPC2366, LPC2368 | NXP ES_LPC2364_66_68 (reference only) | Rev 9.1 (2012-07-01) | 23 |
| LPC2470, LPC2478 | NXP ES_LPC2470_78 (reference only) | Rev 8.1 (2012-07-01) | 9 |
| LPC2109, LPC2119, LPC2129 | NXP ES_LPC2109_19_29_00 (reference only) | Rev 3 (2011-04-01) | 31 |
| LPC2292, LPC2294 | NXP ES_LPC2292_94_00 (reference only) | Rev 3 (2011-04-01) | 31 |
| LPC2212, LPC2214 | NXP ES_LPC2212_14_00 (reference only) | Rev 3 (2011-04-01) | 24 |
| LPC3220 | NXP ES_LPC3220 (reference only) | Rev 9 (2011-06-01) | 10 |
| LPC2365, LPC2367 | NXP ES_LPC2365_67 (reference only) | Rev 6.1 (2012-07-01) | 10 |
| LPC2361 | NXP ES_LPC2361 (reference only) | Rev 8.1 (2012-07-01) | 9 |
| LPC2362 | NXP ES_LPC2362 (reference only) | Rev 7.1 (2012-07-01) | 10 |

</details>

Notes:

- LPC55S6x, LPC55S0x, LPC55S1x, LPC55S2x, LPC55S3x, LPC553x, LPC176x, LPC177x/8x, LPC43x0, LPC18x0, the LPC18xx/LPC43xx flash parts, LPC436x, LPC43Sx0, LPC802, LPC81xM, LPC82x, LPC83x, LPC5410x, LPC5411x, LPC540xx, LPC54018JxM, LPC546xx, LPC51U68, LPC84x, LPC804, LPC11xx, LPC122x, LPC13xx, LPC15xx, LPC175x, LPC407x/8x, MCX A, MCX N, Kinetis K, i.MX RT1170 and i.MX RT1060 (NXP): reference-only records (schema v0.3, or v0.4 for a month-only or undated sheet). NXP's
  terms allow its documents to be reproduced only unmodified, so these records
  keep the erratum id, revisions, our peripheral class and the section, with
  no summary or workaround; the tools say to read the cited section. The
  LPC55S6x revisions (0A, 1B) are read from the package marking, and the
  i.MX RT1170 sheet covers silicon A only and names no part numbers
  (`MIMXRT117x` is our pattern). The LPC176x revisions are `-`, `A` and `C`
  from the package marking (`C` on LQFP100 and TFBGA100 only); the LPC177x/8x
  revisions are `-`, `A`, `E` and `F` (`F` on LPC1774FBD144 only); the LPC43x0
  and LPC18x0 revisions are `A`, `C`, `D` and `F`. Two entries in each list
  `C` only for some parts (ISP.2 with boot ROM 11.2, SRAM.1 with date code 1315 or
  earlier); the records keep `C` as affected. The LPC18xx/LPC43xx flash revisions are `-`,
  `A` and `B`, the LPC436x `A` and `B`, the LPC43Sx0 `C`, `D` and `F`; the
  LPC802, LPC81xM, LPC82x and LPC83x revisions (`0A` to `1D`, `1A`/`2A`/`4C`,
  `1A`/`1B`) come from the package marking only. i.MX RT1060 silicon A and B
  are in the data: their sheets print only a copyright year, so they are
  cited as undated (schema 0.4); the sheets name no part numbers, so
  MIMXRT1061 and MIMXRT1062 are our own, unverified. i.MX RT1050, RT1010,
  RT1015, RT1020, RT1024 and RT1160 are not in the data yet. KL25Z is not
  in the data either: its mask set errata name only "KINETIS_L", not the part.
  Kinetis K64F, K63F and K24F parts (mask 1N83J) are in the data; the sheet
  prints "SEP 2017" with no day, so its date is `2017-09` (schema 0.4), and the
  revision is the mask set, which the sheet does not say how to read. The MCX A
  revisions are mask sets (0P25N, 0P29K); MCXA152/153/142/143 are not in the
  data, since their sheet (MCXA153VLH_0P07H) gives only "3/2024".

### Nordic Semiconductor

16 chip groups, 564 records from 23 documents.

<details>
<summary>All 16 Nordic Semiconductor chip groups</summary>

| Chips | Source document | Revision (date) | Records |
| --- | --- | --- | --- |
| nRF52840 | Nordic nRF52840 Revision 1, 2 and 3 Errata | v2.0, v1.8, v1.4 (2026-05-11) | 63 |
| nRF52832 | Nordic nRF52832 Revision 1, 2 and 3 Errata | v2.7, v2.0, v1.4 (2026-05-11) | 73 |
| nRF52833 | Nordic nRF52833 Revision 1 and 2 Errata | v1.6, v1.4 (2026-05-11) | 42 |
| nRF52820 | Nordic nRF52820 Revision 2 and 3 Errata | v1.5, v1.4 (2026-05-11) | 29 |
| nRF52811 | Nordic nRF52811 Revision 1 and 2 Errata | v1.7, v1.4 (2026-05-11) | 44 |
| nRF52810 | Nordic nRF52810 Revision 1, 2 and 3 Errata | v2.0, v1.7, v1.3 (2026-05-11) | 38 |
| nRF52805 | Nordic nRF52805 Revision 1 and 2 Errata | v1.5, v1.3 (2026-05-11) | 31 |
| nRF5340 | Nordic nRF5340 Revision 1 Errata | v1.9 (2024-03-15) | 41 |
| nRF54L15 | Nordic nRF54L15 Revision 1 and 2 Errata | v1.1, v1.1 (2026-05-12) | 37 |
| nRF54L10 | Nordic nRF54L10 Revision 1 and 2 Errata | v1.1, v1.1 (2026-05-12) | 36 |
| nRF54L05 | Nordic nRF54L05 Revision 1 and 2 Errata | v1.1, v1.1 (2026-05-12) | 36 |
| nRF54LM20A | Nordic nRF54LM20A Revision 1 Errata | v1.0 (2026-05-12) | 20 |
| nRF54LM20B | Nordic nRF54LM20B Revision 1 Errata | v1.0 (2026-05-12) | 20 |
| nRF9161 | Nordic nRF9161 Revision 1 Errata | v1.0 (2024-02-20) | 18 |
| nRF9151 | Nordic nRF9151 Revision 1 and 2 Errata | v1.0 (2024-09-04), v1.0 (2025-07-01) | 18 |
| nRF9160 | Nordic nRF9160 Revision 1 and 2 Errata | v1.3 (2020-03-03), v1.0 (2020-09-21) | 18 |

</details>

Notes:

- nRF52840, nRF52833, nRF52832, nRF52820, nRF52811, nRF52810 and nRF52805: the revision comes from the build code
  (`QIAA-F00`, `QIAA-B00`, `QFAA-G00`, `QDAA-D00` or `QCAA-B00` on the package, or FICR `INFO.VARIANT`); engineering samples and
  the configuration notes of the errata documents are not covered. Other
  nRF52 chips are not in the data yet.
- nRF5340: revision 1 is the only production revision; the build code
  (`QKAA-D00`, `CLAA-D00`) is read as on nRF52. Where it is printed or stored
  was not checked, so the revision map marks `id_source` unverified. 18
  anomalies inherited from Engineering D name build code `QKAA-D00` only, so
  a query for `nRF5340-CLAA` leaves them out and says so.
- nRF54L15: the revision comes from the build code (`QFAA-B00` is revision 1,
  `QFAA-C00` revision 2), as on nRF52; `id_source` is unverified.
- nRF54L10 and nRF54L05: the build-code letter is one earlier than on the
  nRF54L15 (`QFAA-A00` is revision 1, `QFAA-B00` revision 2); `id_source` is
  unverified.
- nRF54LM20A and nRF54LM20B: revision 1 (`PAAA-B00`) is the only revision
  with an errata document; `id_source` is unverified. Both use the same build
  code, so the part number decides which data applies.
- nRF9161: revision 1 (`LACA-A0A`) is the only revision with an errata
  document; `id_source` is unverified. The LTE modem firmware has its own
  release notes, which are not covered.
- nRF9151: revisions 1 (`LACA-A0A`) and 2 (`LACA-A1A`) share build-code
  letter A, so the letter alone is refused as ambiguous; the full marking or
  the revision name tells them apart. `id_source` is unverified. `LACA-A0A` is
  also the nRF9161's build code, so the part number decides which data
  applies.
- nRF9160: revisions 1 (`SICA-B0A`) and 2 (`SICA-B1A`, `SIBA-B1A`,
  `SIAA-B1A`) share build-code letter B, so the letter alone is refused as
  ambiguous; the full marking or the revision name tells them apart.
  `id_source` is unverified.

### Espressif (ESP32)

11 chip groups, 112 records from 11 documents.

<details>
<summary>All 11 Espressif (ESP32) chip groups</summary>

| Chips | Source document | Revision (date) | Records |
| --- | --- | --- | --- |
| ESP32 | Espressif esp-chip-errata | v3.1 (2026-10-21) | 33 |
| ESP32-S3 | Espressif esp-chip-errata | v1.4 (2026-12-11) | 9 |
| ESP32-C3 | Espressif esp-chip-errata | v1.4 (2026-12-11) | 4 |
| ESP32-S2 | Espressif esp-chip-errata | v1.2 (2024-08-19) | 9 |
| ESP32-C6 | Espressif esp-chip-errata | v1.3 (2026-08-18) | 10 |
| ESP32-H2 | Espressif esp-chip-errata | v1.4 (2026-10-09) | 16 |
| ESP32-P4 | Espressif esp-chip-errata | v1.6 (2026-12-11) | 16 |
| ESP32-C5 | Espressif esp-chip-errata | v1.3 (2026-12-11) | 6 |
| ESP32-C61 | Espressif esp-chip-errata | v1.0 (2025-11-20) | 1 |
| ESP32-S31 | Espressif esp-chip-errata | v0.4 (2026-12-11) | 5 |
| ESP32-C2, ESP8684 | Espressif esp-chip-errata | v1.5 (2026-12-11) | 3 |

</details>

### Raspberry Pi

2 chip groups, 47 records from 2 documents. Reference-only records (see [Licensing](#licensing)).

<details>
<summary>All 2 Raspberry Pi chip groups</summary>

| Chips | Source document | Revision (date) | Records |
| --- | --- | --- | --- |
| RP2040 | Raspberry Pi RP2040 Datasheet, Appendix B (reference only) | Release 13 (2026-11-19) | 16 |
| RP2350A, RP2350B, RP2354A, RP2354B | Raspberry Pi RP2350 Datasheet, Appendix D (reference only) | Release 9 (2026-11-19) | 31 |

</details>

Notes:

- RP2040 (Raspberry Pi): reference-only records too, because the datasheet is
  CC BY-ND 4.0. The revision (B0, B1, B2) is the bootrom version byte at
  0x00000013 (1, 2, 3); B2 is also marked `RP2-B2` on the package.
- RP2350 and RP2354 (Raspberry Pi): reference-only, from the same kind of
  datasheet. The stepping (A2, A3, A4) is `CHIP_ID.REVISION` (0x2, 0x3, 0x3):
  A3 and A4 share 0x3, so give the stepping name, which the package marking
  ends with (for example `RP2350A0A3`). RP2350-E3 affects the QFN-60 parts
  (RP2350A, RP2354A) only.

## Repository layout

```
data/<vendor>/<family>/   errata records (errata-*.yaml) and revision maps (revisions-*.yaml)
schema/                   JSON Schemas (v0.4) and the peripheral vocabulary
sources/                  one manifest per vendor: every cited document, its link and SHA-256
importers/                helpers that read vendor documents and cross-check the records
src/core/                 data loader, validator, MCP server and the core tools
src/query/                check_before_coding, search_errata and the prompt (an extension)
reports/sample-checks/    hand-checked samples of records against their documents
evals/                    MCP client eval: questions, expected records and results
tests/                    tests; tests/fixtures holds fake data only
```

More detail:

- Data format: [`schema/README.md`](schema/README.md), with the history of
  each field in [`SCHEMA_PROPOSALS.md`](SCHEMA_PROPOSALS.md)
- Interface for extensions: [`INTERFACE.md`](INTERFACE.md)
- Query tools: [`src/query/README.md`](src/query/README.md)
- Per-vendor import notes: `importers/<vendor>/README.md`

## Development

```sh
uv sync
uv run mcu-errata-mcp-validate data tests/fixtures/data   # schema + cross-file checks
uv run mcu-errata-mcp-report data                         # source links, unverified fields
uv run python importers/sources.py --check              # sources/ matches data/
uv run pytest
uv run python importers/source_tables.py --pdf-dir .cache/source-pdfs --fetch
```

CI runs all five on every pull request and push to `main` and puts the report
(records with unverified fields per chip group, link problems) in the job
summary. The last command needs `pdftotext` from poppler-utils.

`mcu-errata-mcp-report --online` also fetches every source URL, and
`importers/sources.py --fetch` downloads every PDF and compares its SHA-256;
both need the network and run in the weekly workflows. A document the vendor
serves only to a signed-in account is marked `account_required` in
`sources/`, and one the vendor no longer serves at the cited link is marked
`not_available_since`; both are listed as not checked instead of failing.

## Contributing

Corrections and new chip families are welcome; read
[CONTRIBUTING.md](CONTRIBUTING.md) first. In short: work from the vendor
document you have open, write in your own words, copy revisions and dates
exactly, list the document in `sources/<vendor>.yaml`, mark what you could not
confirm, and add the chip group to the [Data coverage](#data-coverage) table
(a test checks it against the data). One pull request per document.

## Roadmap and limits

The plan, the 1.0 checklist and the chip backlog are in
[ROADMAP.md](ROADMAP.md). Known limits today:

- Microcontrollers only: Cortex-A application processors (STM32MP1/MP2) are
  kept out of 1.0.
- NXP and Raspberry Pi records are reference-only, so the agent must read the
  cited section itself.
- Some NXP sheets now need an NXP account to download, and the weekly checks
  cannot verify those files.
- The 1.0 eval measures whether the right records come back, not whether an
  agent writes better code with them; a behaviour eval is planned after 1.0.
- Not on PyPI yet; no tagged release.

## Disclaimer

This project is not affiliated with or endorsed by any of the manufacturers it
covers. Product names are trademarks of their owners. The records are
summaries that can contain mistakes: for anything that matters, read the
cited vendor document, which is the final word.
