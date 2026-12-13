# Espressif errata: discovery notes (stage 0)

Scope of phase 1: ESP32, ESP32-S3, ESP32-C3. ESP32-S2 and ESP32-C6 were added on
2026-12-13 (ROADMAP section 3), ESP32-H2, ESP32-P4, ESP32-C5, ESP32-C61, ESP32-S31 and ESP32-C2 (ESP8684) later the same day. Everything below was read from the
sources listed at the end. Nothing is inferred unless it says so.

## 1. The source: `espressif/esp-chip-errata`

- One Sphinx (`esp-docs`) project builds one errata document per chip series
  ("ESP32 Series SoC Errata", "ESP32-S3 Series SoC Errata", ...). Text is
  reStructuredText under `docs/en/` (and `docs/zh_CN/`).
- License: documentation **CC-BY-SA 4.0**, scripts Apache-2.0 / MIT. See the
  licensing note in section 6.
- Snapshot examined: commit `27c97ff8deaccf716474e2343502ffd5097d0c6f`
  (2026-12-11).

### Files that matter

| Path | Content |
| --- | --- |
| `.lbcf.yml` | Per document: `chip_series`, `version` (e.g. `v3.1`), `revision_date` (`YYYY-MM-DD`), `document_link`, Espressif `doc_id` (e.g. 3709). |
| `docs/conf_common.py` | `ESP32_DOCS`, `ESP32S3_DOCS`, ... : which description files belong to which chip. Also `idf_target_to_chip_series`. |
| `docs/en/02-errata-summary/<target>-errata-summary.rst` | `flat-table` per category: errata number (S3/C3 only), link to the description, `Y` per affected revision (`Y*` = only some batches of that revision). |
| `docs/en/03-errata-description/<target>/*.rst`, `.../shared/*.rst` | One erratum per file. `shared/` files serve several chips. |
| `docs/en/01-chip-identification/<target>/*.rst` | Revision identification: eFuse bits, chip marking, module marking. |
| `docs/en/revision-history/<target>-revision-history.rst` | Document versions with dates; must agree with `.lbcf.yml`. |

### Shape of one erratum file

```
[GPIO-3.14] Within the Same Group of GPIO Pins, Edge Interrupts Cannot Be ...
~~~~~~~~~~~~~
.. only:: esp32            <- one block per chip that includes this file
   .. tags::
      v0.0, v1.0, v1.1, v3.0, v3.1     <- affected revisions for that chip
Description ^^^^   (always)
Reason      ^^^^   (sometimes)
Workarounds ^^^^   (sometimes; may contain `.. only:: <chip>` blocks)
Solution    ^^^^   ":bdg-warning:`No fix` scheduled." or
                   "Fixed in chip revision :bdg-success:`v1.0`." or free text
```

- Newer summaries link descriptions relatively (`:doc:`../03-errata-description/...``),
  categories can start with a digit (`[802.15.4-9538]` on ESP32-H2) and one file
  name holds a `%` (`ledc-unable-to-rearch-100%-duty-cycle.rst`); the importer
  accepts all three and percent-encodes file names in `url` and `archive_url`.
- `[CATEGORY-NNN]` in the heading is the vendor's own errata number. ESP32
  numbers look like `GPIO-3.14`, newer ones like `ADC-183`. The ESP32 document
  renumbered its errata in v3.0 (2025-10-11), so the vendor number is **not**
  stable; our ids must not depend on it.
- Affected revisions are machine-readable twice: in the `tags` block of the
  description and in the summary table. The importer reads both and fails on
  disagreement.
- `Workarounds` and `Solution` can be chip-specific (`.. only::`), e.g. ADC-183
  says "use SAR ADC1" for ESP32-C3 but "control SAR ADC2 from the RTC
  controller" for ESP32-S3. Records are therefore per chip, never shared.
- The HTML build is not section-numbered; every erratum has its own page. The
  stable locator a reader sees is the errata number in the heading.

### Phase-1 contents at the snapshot

| Chip | Document | Version | Date | Errata |
| --- | --- | --- | --- | --- |
| ESP32 | ESP32 Series SoC Errata | v3.1 | 2026-10-21 | 33 (32 own + 1 shared) |
| ESP32-S3 | ESP32-S3 Series SoC Errata | v1.4 | 2026-12-11 | 9 (4 own + 5 shared) |
| ESP32-C3 | ESP32-C3 Series SoC Errata | v1.4 | 2026-12-11 | 4 (1 own + 3 shared) |
| ESP32-S2 | ESP32-S2 Series SoC Errata | v1.2 | 2024-08-19 | 9 (7 own + 2 shared) |
| ESP32-C6 | ESP32-C6 Series SoC Errata | v1.3 | 2026-08-18 | 10 (6 own + 4 shared) |
| ESP32-H2 | ESP32-H2 Series SoC Errata | v1.4 | 2026-10-09 | 16 (9 own + 7 shared) |
| ESP32-P4 | ESP32-P4 Series SoC Errata | v1.6 | 2026-12-11 | 16 (11 own + 5 shared) |
| ESP32-C5 | ESP32-C5 Series SoC Errata | v1.3 | 2026-12-11 | 6 (4 own + 2 shared) |
| ESP32-C61 | ESP32-C61 Series SoC Errata | v1.0 | 2025-11-20 | 1 (shared only) |
| ESP32-S31 | ESP32-S31 Series SoC Errata | v0.4 | 2026-12-11 | 5 (3 own + 2 shared) |
| ESP32-C2 | ESP32-C2 (ESP8684) Series SoC Errata | v1.5 | 2026-12-11 | 3 (1 own + 2 shared) |

## 2. Silicon revisions

### Naming

All three use the **vM.X** scheme (M = major, X = minor), which replaced the
older ECO/Vxxx names. A major change means older software may not run; a minor
change keeps software compatibility (`01-chip-identification/index.rst`).

| Chip | Revisions in the errata document |
| --- | --- |
| ESP32 | v0.0, v1.0, v1.1, v3.0, v3.1 |
| ESP32-S3 | v0.0, v0.1, v0.2 |
| ESP32-C3 | v0.0, v0.1, v0.2, v0.3, v0.4, v1.1 |
| ESP32-S2 | v0.0, v1.0 |
| ESP32-C6 | v0.0, v0.1, v0.2 |
| ESP32-H2 | v0.0, v0.1, v1.2 |
| ESP32-P4 | v0.0, v1.0, v1.3, v3.0, v3.1, v3.2 |
| ESP32-C5 | v0.0, v0.1, v1.0, v1.2 |
| ESP32-C61 | v0.0, v0.1, v0.2, v1.0 |
| ESP32-S31 | v0.0 |
| ESP32-C2 | v0.0, v1.0, v1.1, v1.2, v2.0 |

ESP-IDF's `COMPATIBILITY.md` also lists an ESP32 **v2.0**, which the errata
document does not. We will not add v2.0 to the revision map until an Espressif
errata document lists it.

### Where software reads it

From the errata document (eFuse table):

- ESP32: major is built from `APB_CTRL_DATE[31]`, `EFUSE_BLK0_RDATA5[20]`,
  `EFUSE_BLK0_RDATA3[15]`; minor from `EFUSE_BLK0_RDATA5[25:24]`.
- ESP32-S3 / ESP32-C3: major = `EFUSE_RD_MAC_SPI_SYS_5_REG[25:24]`, minor =
  `EFUSE_RD_MAC_SPI_SYS_5_REG[23]` + `EFUSE_RD_MAC_SPI_SYS_3_REG[20:18]`.
- ESP32-S2: major = `EFUSE_RD_MAC_SPI_SYS_3_REG[19:18]`, minor =
  `EFUSE_RD_MAC_SPI_SYS_3_REG[20]` + `EFUSE_RD_MAC_SPI_SYS_4_REG[6:4]`.
- ESP32-C6: major = `EFUSE_RD_MAC_SPI_SYS_3_REG[23:22]`, minor =
  `EFUSE_RD_MAC_SPI_SYS_3_REG[21:18]`.
- ESP32-H2: major = `EFUSE_RD_MAC_SYS_3_REG[22:21]`, minor =
  `EFUSE_RD_MAC_SYS_3_REG[20:18]`.
- ESP32-P4: major = `EFUSE_RD_MAC_SPI_SYS_2_REG[23]` + `EFUSE_RD_MAC_SPI_SYS_2_REG[5:4]`,
  minor = `EFUSE_RD_MAC_SPI_SYS_2_REG[3:0]` (the document's table splits
  bit 23 and bits 5:0 this way).
- ESP32-C5: major = `EFUSE_RD_MAC_SYS2_REG[5:4]`, minor = `EFUSE_RD_MAC_SYS2_REG[3:0]`.
- ESP32-C61: the same bits as ESP32-C5. Its `docs/conf_common.py` lists `03-errata-description/esp32c61/*.rst`, which matches no file (the only erratum is shared), so the importer lets a wildcard match nothing.
- ESP32-S31: major = `EFUSE_RD_MAC_SYS3_REG[23:22]`, minor = `EFUSE_RD_MAC_SYS3_REG[21:18]`.
- ESP32-C2: major = `EFUSE_BLK2_DATA1_REG[21:20]`, minor = `EFUSE_BLK2_DATA1_REG[19:16]`.

In practice nobody decodes those bits by hand. Cross-checked in Espressif code:

- ESP-IDF: `efuse_hal_chip_revision()` returns `major * 100 + minor`
  (`components/hal/efuse_hal.c`); `esp_chip_info_t.revision` uses the same
  **MXX** format (`esp_chip_info.h`): `301` means v3.1.
- esptool prints `Chip is ESP32-D0WD-V3 (revision v3.1)`; its
  `targets/esp32.py` decodes the ESP32 major bits the same way as the errata
  table (combined bits 0/1/3/7 -> major 0/1/2/3).
- ESP32-S3 v0.0 has a quirk: on some v0.0 chips the minor eFuse field was used
  for something else, and esptool special-cases it (`is_eco0`). Reading raw bits
  can give the wrong answer; the IDF/esptool value is the one to trust.

So the query layer should accept `v3.1`, `3.1` and `301` (MXX). A bare small
integer such as `1` is ambiguous (old ESP-IDF releases reported only the major
number) and must be rejected with a hint, not guessed.

Other ways to identify a revision (chip marking letter, module "specification
identifier", date code) are documented, but they are for humans; we do not need
them as `id_value`. They could become `aliases` later (see proposals).

## 3. Part numbers

The errata documents speak of a **series** ("ESP32 series of SoCs") and never
list ordering codes. Variant names exist in other Espressif sources (esptool:
`ESP32-D0WD-V3`, `ESP32-PICO-V3-02`, `ESP32-S3-PICO-1`, `ESP8685`, ...), but the
errata document does not say which of them it covers.

Decision for data: `part_numbers` holds the series name exactly as the document
writes it: `ESP32`, `ESP32-S3`, `ESP32-C3`. The one document filed under two
names, "ESP32-C2 (ESP8684) Series SoC Errata" (`chip_series` ESP8684,
`soc_series_base_filter` ESP32-C2 in `.lbcf.yml`), gets both: `ESP32-C2`, `ESP8684`. ESP8685/ESP8686 (ESP32-C3 package
variants per esptool) are **not** added until an errata document names them.

Consequence: the core's prefix matching (`part_matches`) is too loose for
Espressif names. `ESP32-S2` matches `ESP32`, `ESP32-S31` matches `ESP32-S3`, and
`ESP32-S3-WROOM-1` matches both `ESP32` and `ESP32-S3` (ambiguous). See proposal
P1. The query layer works around it: exact series match first, then the most
specific match, then a guard against other known series names.

Agents usually know the ESP-IDF target name (`esp32`, `esp32s3`, `esp32c3`),
which equals our family slug; the query layer accepts it too.

## 4. Mapping to schema v0.1

| Schema field | Source |
| --- | --- |
| `id` | `espressif-<family>-<peripheral>-<slug>`, slug from the description file name. |
| `vendor_ref` | `[CATEGORY-NNN]` from the heading. |
| `part_numbers` | Series name (see 3). |
| `affected_silicon_revisions` | `tags` block for that chip (checked against the summary table). |
| `fixed_in_revision` | "Fixed in chip revision vX.Y" -> that revision; "No fix" -> `null`; anything else -> `null` + `unverified_fields: [fixed_in_revision]`. |
| `peripheral` | From the summary-table category, mapped to lower-case names (see 5). |
| `title`, `description_summary`, `trigger_conditions`, `workaround.*`, `detectability` | Written by hand in our own words (editorial file), never generated from vendor text. |
| `source.document_id` | `esp-chip-errata-<target>` (the project slug the PDF is named after); the Espressif `doc_id` is kept in the import manifest. |
| `source.document_revision`, `source.date` | `.lbcf.yml` `version` / `revision_date`, checked against the revision history. |
| `source.url` | The erratum's own page: `https://docs.espressif.com/projects/esp-chip-errata/en/latest/<target>/03-errata-description/<dir>/<file>.html`. |
| `source.section` | The errata number as printed (e.g. `GPIO-3.14`), because the document has no section numbers (proposal P3). |

## 5. Peripheral names

Espressif categories do not all have a preferred schema name. Proposed mapping:
CPU -> `core`, Cache -> `cache`, GPIO -> `gpio`, ULP -> `ulp`, Reset -> `reset`,
Clock -> `clock`, RTC -> `rtc`, Watchdog -> `watchdog`, UART -> `uart`,
TWAI -> `twai`, LEDC -> `ledc`, RMT -> `rmt`, LCD -> `lcd`, USB-OTG -> `usb_otg`,
Touch Sensor -> `touch`, SAR ADC -> `adc`, Analog Power -> `power`.
The query layer adds synonyms (`can` -> `twai`, `usart` -> `uart`, `pwm` -> `ledc`,
`cpu` -> `core`); see proposal P4.

## 6. Licensing

The source text is CC-BY-SA 4.0. We copy no text: every summary is written in
our own words from the facts in the document, and each record links to and names
its source. The summaries are still based on that text, so the maintainers
decided (2026-12-13) to license the Espressif data under the same terms:
`data/espressif/` and `importers/espressif/editorial/` are CC BY-SA 4.0
(`data/espressif/LICENSE`, copied from the source repository). The rest of
`data/` stays CC BY 4.0.

## Sources

- https://github.com/espressif/esp-chip-errata (commit `27c97ff8`), files named above.
- https://github.com/espressif/esptool `esptool/targets/esp32.py`, `esp32s3.py`, `esp32c3.py`.
- https://github.com/espressif/esp-idf `components/hal/efuse_hal.c`,
  `components/esp_hw_support/include/esp_chip_info.h`, `COMPATIBILITY.md`.
