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
  <a href="docs/COVERAGE.md"><img src="https://img.shields.io/badge/data-coverage-blue" alt="Data coverage"></a>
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
sheets, for microcontrollers from STMicroelectronics, Texas Instruments, NXP,
Nordic Semiconductor, Espressif and Raspberry Pi. Every record cites the
document, its revision, date and section, with a link.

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

| Manufacturer | Product lines | Record type | Data licence |
| --- | --- | --- | --- |
| STMicroelectronics | STM32 microcontrollers of the C, F, G, H, L, N, U, WB, WBA and WL series | Full | CC BY 4.0 |
| Texas Instruments | MSP430, MSPM0, TM4C, C2000, Hercules, SimpleLink CC13xx/CC26xx, AM13E | Full | CC BY 4.0 |
| NXP | LPC, MCX, Kinetis K, i.MX RT | Reference-only | CC BY 4.0 |
| Nordic Semiconductor | nRF52, nRF53, nRF54L, nRF91 | Full | CC BY 4.0 |
| Espressif | ESP32 series | Full | CC BY-SA 4.0 |
| Raspberry Pi | RP2040, RP2350 | Reference-only | CC BY 4.0 |

*Full* records carry the description, trigger conditions and workaround in
our own words; *reference-only* records carry the erratum id, revisions,
peripheral and the section to read, because the vendor's terms do not allow
summaries (see [Licensing](#licensing)). How many chip groups, records and
documents each manufacturer has today, and which document revision every chip
group reflects, is in [docs/COVERAGE.md](docs/COVERAGE.md); CI checks that
page against the data on every run, so it does not go out of date.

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
  supported versions and one in between): per-family data tests, the
  coverage tables in [docs/COVERAGE.md](docs/COVERAGE.md) and the MCP tools.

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

[docs/COVERAGE.md](docs/COVERAGE.md) lists every chip group with data: the
part numbers it covers, the document its records come from, the revision and
date they reflect and the number of records, with per-manufacturer totals.
Under each manufacturer's table, notes say how to give the silicon revision
for those chips and list the known gaps. A test compares the page with the
data on every CI run. Planned families and their order are in
[ROADMAP.md](ROADMAP.md).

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
confirm, and add the chip group to [docs/COVERAGE.md](docs/COVERAGE.md)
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
