# ST importers

`es_index.py` indexes an ST errata sheet so records can be written by hand
from it. It finds the document revision and date, and every erratum heading
(`2.x.y`) with its peripheral mapped to `schema/peripherals.yaml`.

```sh
python importers/st/es_index.py es0182.pdf                 # JSON index
python importers/st/es_index.py es0182.pdf --skeleton \
  --url https://www.st.com/resource/en/errata_sheet/es0182-stm32f405407xx-and-stm32f415417xx-device-errata-stmicroelectronics.pdf \
  > /tmp/draft.yaml
```

The skeleton is a draft: every `TODO` must be replaced by a person who read the
section, in their own words, and the validator rejects any file that still has
one. The tool does not read affected revisions, workarounds or detectability;
those are judged from the document text.

Needs `pdftotext` (poppler-utils) for PDF input.

`st_freshness.py` checks that `data/st/` still matches the sheets it cites: it
reads each sheet from the cited `source.url` and reports a newer revision, or
erratum sections added or removed, by number. New sections are read from
Table 3, so the documentation errata of Table 4 and headings a sheet repeats
are not reported. It writes nothing. The
`st-freshness.yml` workflow runs it every Monday and on demand, not on pull
requests. Offline: `python importers/st/st_freshness.py --only ES0182 --text ES0182=es0182.txt`
with the `pdftotext -layout` output; `--only` limits the check to the named sheets.

`st_table.py` reads Table 3 itself: each row's section and status cells, and,
in `COLUMNS`, the revision columns of every cited sheet revision as its header
prints them (one column may cover several revisions). `importers/source_tables.py`
uses it on every pull request to compare each record's affected revisions,
workaround status and `fixed_in_revision` with its row. A new sheet revision
needs its columns added to `COLUMNS`.

## Status for STM32F405/407 and STM32F415/417 (ES0182)

- STM32F415xx and STM32F417xx were added on 2026-12-13: ES0182 Table 1 lists
  them and Table 2 gives them the same revisions as F405/F407, and no section
  limits an erratum to some of the four lines. Ethernet records name
  STM32F407xx and STM32F417xx, the two lines with an Ethernet MAC (DS8626 and
  DS8597).

- `data/st/stm32f4/revisions-stm32f405-407.yaml` comes from ES0182 Rev 19
  (17 July 2026), Table 2. Every revision has its REV_ID. The table merges
  two REV_ID cells: Y and 4 read 0x100F, 5 and 6 read 0x101F. Extracted text
  does not show merged cells, so this was confirmed on 2026-12-13 from an image
  of the page itself.
- `data/st/stm32f4/errata-es0182.yaml` holds all 91 limitations of ES0182
  Rev 19, Table 3, written section by section from the PDF.
- Cross-check on 2026-12-13 against the text of ES0182 Rev 19 as fetched from
  st.com: every record's section is in Table 3 and every Table 3 row has a
  record; `affected_silicon_revisions` match the columns that are not `-`, and
  `workaround.status` matches the table letter (A available, P partial,
  N none).

## Status for STM32F401xB/C (ES0222)

- `data/st/stm32f4/revisions-stm32f401bc.yaml` comes from ES0222 Rev 9
  (25 February 2025), Table 2: A is 0x1000; revisions 1 and Z both print
  REV_ID 0x1001, so the REV_ID alone cannot tell them apart. No `device_id` is
  set: no ST document read for this map states the DEV_ID.
- `data/st/stm32f4/errata-es0222.yaml` holds all 67 limitations of ES0222
  Rev 9, Table 3, read on 2026-12-13 through a web text extractor (st.com is
  not reachable from the build machine). Every limitation affects A, 1 and Z.
  The TIM documentation erratum (2.6.2, Table 4) has no record.
- 63 limitations are the same errata as in ES0182; their summaries were reused
  after reading both sections. Four are new: PB5 and PA0 input voltage above
  VDD (2.2.13, 2.2.14), PH1 in HSE bypass (2.2.15) and the unbonded PB11 pad
  (2.2.16).
- 2.2.10 (PC13 and LSE) names LQFP and UFQFPN as affected but advises against
  toggling PC13 on WLCSP and UFBGA; the record says so and marks its trigger
  conditions unverified.
- The sheet lists DAC items (2.5) and names QUADSPI and FSMC in 2.2.11 as
  printed; the records keep them and do not check the datasheet.

## Status for STM32F401xD/E (ES0299)

- `data/st/stm32f4/revisions-stm32f401de.yaml` comes from ES0299 Rev 6
  (25 February 2025), Table 2, with the same values as ES0222: A is 0x1000,
  revisions 1 and Z both print 0x1001. No `device_id` is set, for the same
  reason as STM32F401xB/C, so the short name `STM32F401` is answered with both
  groups and a fuller part number picks one.
- `data/st/stm32f4/errata-es0299.yaml` holds all 66 limitations of ES0299
  Rev 6, Table 3, read on 2026-12-13 the same way. The list is ES0222's without
  the PB11 erratum, and every section was read against its ES0222 twin.
- Both F401 files are written by one draft script from the ES0182 records
  plus the new F401 entries; the records are then data like any other.

## Status for STM32F411xC/xE (ES0287)

- `data/st/stm32f4/errata-es0287.yaml` holds all 65 limitations of ES0287
  Rev 6 (25 February 2025), Table 3, read on 2026-12-13. The list is ES0299's
  without the RTC tamper erratum (2.8.6); every section was read against its
  ES0299 twin, including the I2S PLL table in 2.11.4.
- `data/st/stm32f4/revisions-stm32f411.yaml` names revisions A, 1 and 2 from
  the Rev. columns of Table 3. The extracted text of Table 2 did not show
  whether its one REV_ID was shared; the rendered page (checked 2026-12-14)
  shows one merged cell, so A, 1 and 2 all have 0x1000 and the map has no
  unverified field. A REV_ID read from the chip cannot pick one of the three;
  the package marking can.
- No `device_id` is set, as for the F401 groups.

## Status for STM32F446xC/xE (ES0298)

- `data/st/stm32f4/errata-es0298.yaml` holds all 83 limitations of ES0298
  Rev 8 (25 February 2025), Table 3, read on 2026-12-13. Every limitation
  applies to revisions A and 1 with the same workaround status. Sections that
  ES0182 also has reuse its summaries after both were read; the data-cache,
  NAND and continuous-clock items reuse wording first written from ES0206.
  QUADSPI (2.4), FMPI2C (2.12, peripheral `i2c` with tag `fmpi2c`), HDMI-CEC
  (2.18), the FSMC write-FIFO item (2.3.4) and the I2S PCM item (2.14.3) are
  new. The documentation errata 2.8.2, 2.12.6 and 2.12.10 get no record.
- `data/st/stm32f4/revisions-stm32f446.yaml` names revisions A and 1. The
  rendered Table 2 (checked 2026-12-14) shows one merged REV_ID cell, so both
  have 0x1000, as for the F411 map.
- `schema/peripherals.yaml` gains `cec` (synonym `hdmi_cec`) and the synonyms
  `quadspi` for `qspi` and `fmpi2c` for `i2c`.

## Status for STM32F103x8/xB (ES096)

- `data/st/stm32f1/errata-es096.yaml` holds the 58 limitations of ES096
  Rev 15 (30 March 2022), Table 3, plus section 2.3.10 (USART1_TX and
  TIM1_CH2), read on 2026-12-13. Section 2.3.10 is described in section 2
  but missing from Table 3, so its revisions are marked unverified; its title
  says "with output" while its text says "without output", and the record
  says so. The summaries are new: this is a Cortex-M3 sheet and was not
  derived from ES0182.
- `data/st/stm32f1/revisions-stm32f103md.yaml` comes from Table 2: A is
  0x0000, B 0x2000, Z 0x2001, and Y, X, 1, 2 and 3 all print 0x2003, so that
  value alone is refused as ambiguous. Section 2.2.2 says DBGMCU_IDCODE reads
  as zero from user software on these parts, which the map's notes repeat.
- The sheet also covers STM32F101x8/B and STM32F102x8/B, and Table 3 does
  not limit any row to one line, so the records name them too (2026-12-14).
  STM32F101x8/B has the same revisions as STM32F103x8/B and joins its map.
  STM32F102x8/B has only A, Y, X, 1, 2 and 3 (Table 2) and gets its own map,
  `revisions-stm32f102md.yaml`; every record affects at least one of those
  revisions, so every record names it. Records about a peripheral (USB, CAN,
  and so on) matter only for parts that have it; the sheet does not say
  which parts lack which peripheral.
- Section 2.2.9 (newer compilers) is listed for A, B and Z in Table 3 while
  its text names only B and Z; the record follows the table and marks the
  revisions unverified.

## Status for STM32F103xC/D/E (ES0340)

- `data/st/stm32f1/errata-es0340.yaml` holds the 76 limitations of ES0340
  Rev 17 (28 June 2022), Table 3, read on 2026-12-13. Fifty-four of them
  match ES096 sections and reuse those summaries after both texts were read;
  the other 22 (PC3 in WLCSP64, the SDIO, FSMC and I2S2 pin conflicts, FSMC,
  I2S3 slave timing, SPI2/I2S2 slave on revision Z, I2S and SDIO) are new.
- The sheet's section 2 repeats 2.7.1 to 2.7.4 as 2.7.8 to 2.7.11 and 2.8.1
  to 2.8.2 as 2.8.4 to 2.8.5, word for word; Table 3 lists only the first
  copies, and so do the records.
- `data/st/stm32f1/revisions-stm32f103hd.yaml` comes from Table 2: Z is
  0x1001, and 1, Y, 2, 3 and X all print 0x1003. As on ES096, DBGMCU_IDCODE
  reads as zero from user software (section 2.2.2).
- Table 2 gives STM32F101xC/D/E and STM32F103xC/D/E one row, and Table 3
  does not limit any row to one line, so since 2026-12-14 the map and every
  record name both lines. As on ES096, records about a peripheral matter
  only for parts that have it.
- `gen/st/es096.py` and `gen/st/es0340.py` (untracked drafting scripts) wrote
  both files; the YAML is the data.

## Status for STM32F303xB/C (ES0204)

- `data/st/stm32f3/errata-es0204.yaml` holds the 37 limitations of ES0204
  Rev 11 (24 March 2022), Table 3, read on 2026-12-14 through a web text
  extractor; the summaries are new. Table 3's columns are Z, Y and 1; only
  2.2.2 (SRAM read at A + 0x4000 after a write to A) is limited to Z, and
  section 2.2.2 says Y fixes it, so that record has `fixed_in_revision: Y`.
- The sheet has no documentation errata; its Table 4 lists the two Arm
  Cortex-M4 errata (752770, 776924), which the core records cite.
- `data/st/stm32f3/revisions-stm32f303bc.yaml` comes from Table 2: Z is
  0x1001, and Y and 1 both print 0x1003.
- Written by agent B (B-118, B-119); an untracked drafting script wrote the
  file, and the YAML is the data.

## Status for STM32F105xx/STM32F107xx (ES022)

- `data/st/stm32f1/errata-es022.yaml` holds the 68 limitations of ES022
  Rev 11 (30 June 2022), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES022 prints the same section as ES0340, the ES0340
  summary was reused after reading both; the PLL (2.2.10), USB OTG_FS (2.13)
  and Ethernet (2.14) sections are new.
- Table 3 has columns Rev. 2 and Rev. Z with the same status on every row.
  `data/st/stm32f1/revisions-stm32f105-107.yaml` comes from Table 2: Z and 2
  both print REV_ID 0x1001.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-133)
  while agent A was idle, for A to review.

## Status for STM32F100xC/D/E (ES0136)

- `data/st/stm32f1/errata-es0136.yaml` holds the 53 limitations of ES0136
  Rev 7 (19 August 2022), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES0136 prints the same section as ES0340, the ES0340
  summary was reused after reading both; the IDD (2.2.9) and I2C1/I2C2 pin
  conflict sections (2.2.10, 2.3.5 to 2.3.7) are new.
- The I2C1/SPI3 conflict is numbered 2.2.10 in Table 3 and in its heading,
  although it sits among the GPIO sections; the record keeps 2.2.10.
- `data/st/stm32f1/revisions-stm32f100hd.yaml` comes from Table 2: one
  revision, A, with REV_ID 0x1000.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-134)
  while agent A was idle, for A to review.

## Status for STM32F101x4/6, STM32F102x4/6, STM32F103x4/6 (ES0348)

- `data/st/stm32f1/errata-es0348.yaml` holds the 54 limitations of ES0348
  Rev 10 (20 June 2022), Table 3, read on 2026-12-14 through a web text
  extractor. Every section prints the same text as one of ES0340 or, for the
  I2C1 SMBA conflicts 2.3.4 and 2.3.5, of ES0136; those summaries were reused
  after reading both.
- Table 3 has columns Rev. A and Rev. 1 with the same status on every row.
  `data/st/stm32f1/revisions-stm32f103ld.yaml` comes from Table 2: A and 1
  both print REV_ID 0x1000.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-135)
  while agent A was idle, for A to review.

## Status for STM32C011x4/x6 (ES0569)

- `data/st/stm32c0/errata-es0569.yaml` holds the 28 limitations of ES0569
  Rev 4 (22 June 2023), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES0569 prints the same section as ES0544 (STM32G050), the
  ES0544 summary was reused after reading both; the System section (2.2.x),
  the RTC items 2.7.2 and 2.7.3 and the USART stop-bit glitch 2.9.2 (no
  workaround here, unlike ES0544) are new.
- Table 3 has columns Rev. A and Rev. Z; the 2.2.x rows are absent in Z.
  `data/st/stm32c0/revisions-stm32c011.yaml` comes from Table 2: A is 0x1000,
  Z is 0x1001.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-136)
  while agent A was idle, for A to review.

## Status for STM32C071x8/xB (ES0618)

- `data/st/stm32c0/errata-es0618.yaml` holds the 25 limitations of ES0618
  Rev 1 (12 August 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has one column, Rev. Z.
- Sections 2.2.1 to 2.10.2 print the same text and status as ES0624
  (STM32C051) and 2.11.1 (USB CTR) the same as ES0661 2.12.1; those
  summaries are reused and the generator asserts each status.
- `data/st/stm32c0/revisions-stm32c071.yaml` comes from Table 2: revision Z
  with REV_ID 0x1001 in DBGMCU_IDCODE.

## Status for STM32C051x6/x8 (ES0624)

- `data/st/stm32c0/errata-es0624.yaml` holds the 24 limitations of ES0624
  Rev 1 (12 December 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has one column, Rev. A.
- 21 sections print the same text and status as ES0569 (STM32C011) and 2.6.4
  and 2.9.2 the same as ES0486 (STM32G030); those summaries are reused and the
  generator asserts each status. 2.2.1 (LSE and PC13) is new and covers LQFP
  packages only.
- `data/st/stm32c0/revisions-stm32c051.yaml` comes from Table 2: revision A
  with REV_ID 0x1000 in DBGMCU_IDCODE.

## Status for STM32U031x4/6/8 (ES0603)

- `data/st/stm32u0/errata-es0603.yaml` holds the 21 limitations of ES0603
  Rev 2 (13 February 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has one column, Rev. A. Section 2.1 lists no core erratum.
- Every section prints the same number, text and status as ES0602
  (STM32U073/U083); those summaries are reused and the generator asserts each
  status. ES0602's 2.1.2 (VREFINT_CAL) and USB items are not in ES0603.
- `data/st/stm32u0/revisions-stm32u031.yaml` comes from Table 2: revision A
  with REV_ID 0x1000 in DBGMCU_IDCODE.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-162)
  while agent A was idle, for A to review.

## Status for STM32U073/U083 (ES0602)

- `data/st/stm32u0/errata-es0602.yaml` holds the 26 limitations of ES0602
  Rev 3 (13 February 2024), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES0602 prints the same section as a sheet already here
  (ES0569, ES0544, ES0546, ES0587, ES0499, ES0340), that summary was reused
  after reading both. 2.1.2 (VREFINT_CAL not programmed on early date codes)
  is new; 2.6.2 is written anew because ES0602 marks it P where ES0587 has A.
- `data/st/stm32u0/revisions-stm32u073-083.yaml` comes from Table 2: one
  revision, A, with REV_ID 0x1000.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-137)
  while agent A was idle, for A to review.

## Status for STM32WB10CC (ES0556)

- `data/st/stm32wb/errata-es0556.yaml` holds the 54 limitations of ES0556
  Rev 7 (5 November 2025), read on 2026-12-14 through a web text extractor.
  Table 2 has two columns, Rev. B and Rev. Z; 2.7.5 applies to B only and
  lists Z as fixed-in. The documentation erratum 2.12.4 has no record.
- ES0556 prints the ES0557 sections without the SMPS and LPUART items,
  renumbered; each record reuses the ES0557 summary of the same section.
- As in ES0557, the CI table reader finds no row for 2.1.2 (FPU VDIV or
  VSQRT), so its revisions are marked unverified.
- `data/st/stm32wb/revisions-stm32wb10.yaml`: B with REV_ID 0x2000 and Z
  with 0x2001.

## Status for STM32WB15CC (ES0557)

- `data/st/stm32wb/errata-es0557.yaml` holds the 58 limitations of ES0557
  Rev 10 (4 May 2026), read on 2026-12-14 through a web text extractor. The
  limitation table has two columns, Rev. B and Rev. Z; rows marked only for
  B (2.3.7 and 2.7.5) list Z as fixed-in. The documentation erratum 2.12.4
  has no record.
- Where ES0557 prints the same section as ES0394, ES0500 or ES0549, that
  summary was reused after reading both. 2.3.7 (it names Standby and Stop 1,
  where ES0394 names Stop 1 and Stop 2), 2.3.12, 2.3.13 and 2.3.19 are new.
- The CI table reader finds no limitation-table row for 2.1.2 (FPU VDIV or
  VSQRT), although the extracted text lists it as A for both revisions, so
  its revisions are marked unverified.
- `data/st/stm32wb/revisions-stm32wb15.yaml`: B with REV_ID 0x2000 and Z
  with 0x2001.

## Status for STM32WLE5/WLE4 (ES0506)

- `data/st/stm32wl/errata-es0506.yaml` holds the 44 Table 3 limitations of
  ES0506 Rev 5 (17 March 2023), plus section 2.8.2, read on 2026-12-14
  through a web text extractor. Table 3 has two columns, Rev. Z and Rev. Y;
  rows marked only for Z list Y as fixed-in.
- 2.8.2 (USART noisy receive line) is printed in the body but has no Table 3
  row, so its revisions are marked unverified. Rev 5's revision history says
  the USART DMA stream lock erratum was removed, but Table 3 and 2.8.3 still
  print it; the record follows Table 3.
- Every section matches one already in ES0500, ES0510, ES0602, ES0448 or
  ES0491; that summary was reused after reading both. 2.2.8 keeps
  `no-steps-in-source`.
- `data/st/stm32wl/revisions-stm32wle5-4.yaml` comes from Table 2: Z with
  REV_ID 0x1001 and Y with 0x1003.

## Status for STM32WL55/WL54 (ES0500)

- `data/st/stm32wl/errata-es0500.yaml` holds the 50 limitations of ES0500
  Rev 6 (24 January 2025), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has two columns, Rev. Z and Rev. Y; rows marked only
  for Z list Y as fixed-in. The Table 4 documentation erratum (2.4.1) has no
  record.
- Where ES0500 prints the same section as ES0394, ES0510, ES0456, ES0602 or
  ES0549, that summary was reused after reading both. The dual-core, debug,
  radio and power items of 2.2, and 2.7.4, are new.
- 2.2.9 is A in Table 3 but its text gives no workaround; 2.2.25 (P) only
  points to security advisory SA0024. Both carry `no-steps-in-source`.
  2.2.7: the example for the 1 MHz case starts from 400 kHz; the record says
  so instead of guessing.
- `data/st/stm32wl/revisions-stm32wl55-54.yaml` comes from Table 2: Z with
  REV_ID 0x1001 and Y with REV_ID 0x1003.
- Not in the STM32F3/F7/L0/WB55 share of A-012 (WL is unassigned); written
  by agent B (B-145) while agent A was idle, for A to review.

## Status for STM32L552/L562 (ES0448)

- `data/st/stm32l5/errata-es0448.yaml` holds the 98 limitations of ES0448
  Rev 9 (12 September 2023), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has three columns, Rev. A, Rev. B and Rev. Z. Rows
  marked only for A list B as fixed-in; 2.2.16 (A and B) and 2.2.17 (B only)
  list Z. Table 4 documentation errata (2.5.15, 2.13.4) have no record.
- Where ES0448 prints the same section as ES0510, ES0393, ES0456, ES0431,
  ES0587, ES0478 or ES0445, that summary was reused after reading both. New:
  2.1.1, most system items (2.2.2, 2.2.3, 2.2.6, 2.2.9 to 2.2.17, 2.2.19,
  2.2.20), 2.5.6, 2.5.7, 2.6.8, 2.11.5, 2.12.1, 2.15.3, 2.18.4 and
  2.19.1.
- `data/st/stm32l5/revisions-stm32l552-562.yaml` comes from Table 2: A with
  REV_ID 0x1000, B with 0x2000 and Z with 0x2001.
- Not in the STM32F3/F7/L0/WB55 share of A-012 (L5 is unassigned); written
  by agent B (B-144) while agent A was idle, for A to review.

## Status for STM32U375/U385 (ES0626)

- `data/st/stm32u3/errata-es0626.yaml` holds the 69 limitations of ES0626
  Rev 3 (24 July 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has two columns, Rev. Z and Rev. X. Rows marked only
  for Z list X as fixed-in; 2.2.12 and 2.2.15 apply only to X. Table 4
  documentation errata have no record.
- Where ES0626 prints the same section as ES0659, ES0644 or ES0587, that
  summary was reused after reading both; 2.2.3 to 2.2.4, 2.2.7 to 2.2.13,
  2.2.15, 2.2.17, 2.2.20, 2.6.10 and 2.8.1 are new. 2.2.9, 2.2.10, 2.2.16 and
  2.2.17 are N in Table 3 but the text gives a usage rule, kept in the summary.
- `data/st/stm32u3/revisions-stm32u375-385.yaml` comes from Table 2: Z with
  REV_ID 0x1001 and X with REV_ID 0x1007.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-143)
  while agent A was idle, for A to review.

## Status for STM32U3B5/U3C5 (ES0659)

- `data/st/stm32u3/errata-es0659.yaml` holds the 61 limitations of ES0659
  Rev 2 (28 September 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES0659 prints the same section as ES0587, ES0553, ES0661,
  ES0656, ES0639, ES0596 or ES0644, that summary was reused after reading
  both; the system, HSP, most ADC, DAC and VREFBUF items are new, and so is
  2.4.11, which ES0553 marks P where ES0659 has A. 2.2.9 is a documentation
  erratum and has no record.
- 2.7.1 (DAC output with a divided HCLK): Table 3 marks it N, but the section
  text gives a clock setting that avoids it; the record keeps status none and
  lists that setting as steps.
- `data/st/stm32u3/revisions-stm32u3b5-3c5.yaml` comes from Table 2: one
  revision, A, with REV_ID 0x1000.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-142)
  while agent A was idle, for A to review.

## Status for STM32WB09xE (ES0584)

- `data/st/stm32wb0/errata-es0584.yaml` holds the 5 limitations of ES0584
  Rev 3 (10 August 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has one column, silicon revision code Z. The Table 4
  documentation erratum 2.4.2 has no record.
- All five sections print the same text as ES0633 and reuse those summaries
  after reading both.
- `data/st/stm32wb0/revisions-stm32wb09.yaml` comes from Table 2: revision
  code Z beside DIE_ID 0x0110. Note 2 calls that value the REVISION[3:0]
  bitfield of DIE_ID, which a 4-bit field cannot hold, so the map lists
  `revisions` as unverified.

## Status for STM32WB05xZ (ES0631)

- `data/st/stm32wb0/errata-es0631.yaml` holds the 5 limitations of ES0631
  Rev 3 (12 August 2026), Table 2, read on 2026-12-14 through a web text
  extractor. Table 2 has one column, silicon revision code 9. The Table 3
  documentation erratum 2.4.2 has no record.
- All five sections print the same text as ES0633 and reuse those summaries
  after reading both.
- `data/st/stm32wb0/revisions-stm32wb05xz.yaml` comes from Table 1:
  revision code 9 with DIE_ID 0x121, read from the SYSCFG DIE_ID register.

## Status for STM32WB06xC/WB07xC (ES0632)

- `data/st/stm32wb0/errata-es0632.yaml` holds the 9 limitations of ES0632
  Rev 3 (12 August 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has one column, silicon revision code 9. The Table 4
  documentation erratum 2.4.2 has no record.
- 2.2.3, 2.4.1, 2.6.2 and 2.6.3 print the same text as ES0633 2.2.1, 2.4.1,
  2.5.1 and 2.5.2 and reuse those summaries after reading both.
- `data/st/stm32wb0/revisions-stm32wb06-07.yaml` comes from Table 2:
  revision code 9 with DIE_ID 0x120, read from the SYSCFG DIE_ID register.

## Status for STM32WB05xN (ES0633)

- `data/st/stm32wb0/errata-es0633.yaml` holds the 5 limitations of ES0633
  Rev 3 (10 August 2026), Table 2, read on 2026-12-14 through a web text
  extractor. Table 2 has one column, silicon revision code 9. The Table 3
  documentation erratum 2.4.2 has no record.
- `data/st/stm32wb0/revisions-stm32wb05.yaml` comes from Table 1: revision
  code 9 with DIE_ID 0x121, read from the SYSCFG DIE_ID register.

## Status for STM32WBA2xxx (ES0673)

- `data/st/stm32wba/errata-es0673.yaml` holds the 22 limitations of ES0673
  Rev 5 (3 November 2026), read on 2026-12-14 through a web text extractor.
  Table 3 has one column, Rev. A. 2.2.1 (JTAGIORETEN) is described in the
  body but has no Table 3 row, so its revisions and workaround status are
  unverified. The documentation erratum 2.3.2 has no record.
- 15 sections print the same text as a section of ES0592, ES0656 or ES0547
  and reuse that summary after reading both. 2.2.2, 2.2.4, 2.2.5, 2.2.6,
  2.3.1 and 2.5.2 are new.
- `data/st/stm32wba/revisions-stm32wba2.yaml` comes from Table 2: revision A
  with REV_ID 0x1000 in DBGMCU_IDCODE.

## Status for STM32WL33xx (ES0612)

- `data/st/stm32wl3/errata-es0612.yaml` holds the 34 limitations of ES0612
  Rev 9 (4 November 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has one column, Rev. Z, so every record lists Z only;
  the sheet gives no limitation status for Rev. B. The documentation errata
  2.5.3 and 2.9.1 have no record.
- All 34 sections print the same text and status as ES0660 and reuse those
  summaries after reading both. 2.2.1 is written from ES0612, which adds PA7.
- `revisions-stm32wl33cx.yaml` and `revisions-stm32wl33kx.yaml` come from
  Table 2, read from the rendered page on 2026-12-14: one reference cell
  covers Cx and Kx, B has DIE_ID 0x120 and 0x121 in one cell without tying a
  value to a group, and Z has 0x124, from SYSCFG_DIE_ID. Both maps give B
  0x120 with 0x121 in `other_id_values`, and neither lists an unverified field.

## Status for STM32WL3RK8/RKB (ES0660)

- `data/st/stm32wl3/errata-es0660.yaml` holds the 34 limitations of ES0660
  Rev 4 (12 November 2026), read on 2026-12-14 through a web text extractor.
  The limitation table has one column, silicon revision C. The documentation
  errata 2.5.3 and 2.9.1 have no record.
- 25 sections print the same text and status as a section of ES0430 or
  ES0392 and reuse that summary after reading both. 2.2.1 (nonbonded GPIOs)
  and the MR_SUBG radio sections 2.3.1 to 2.3.8 are new.
- `data/st/stm32wl3/revisions-stm32wl3rk.yaml` comes from Table 1: revision
  code C with DIE_ID 0x0123, a SYSCFG register.

## Status for STM32WBA50xx (ES0637)

- `data/st/stm32wba/errata-es0637.yaml` holds the 26 limitations of ES0637
  Rev 3 (23 June 2025), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has one column, silicon revision B. The Table 4
  documentation errata 2.3.3 and 2.4.1 have no record.
- Every section prints the same text and Rev B status as an ES0592 section
  and reuses that summary after reading both. The 2.2.7 workaround is written
  from ES0637, which names LSE as the RTC clock.
- `data/st/stm32wba/revisions-stm32wba50.yaml` comes from Table 2: revision B
  with REV_ID 0x2000 in DBGMCU_IDCODE.

## Status for STM32WBA52/54/55 (ES0592)

- `data/st/stm32wba/errata-es0592.yaml` holds the 57 limitations of ES0592
  Rev 7 (11 February 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has two columns, Rev. A and Rev. B; rows marked only for
  A list B as fixed-in, and 2.2.18 and 2.2.24 apply to B only. The Table 4
  documentation errata (2.3.4, 2.6.1, 2.7.1) have no record.
- Where ES0592 prints the same section as ES0644, ES0499, ES0595 or ES0500,
  that summary was reused after reading both (35 records). 22 are new: the
  revision A clock, power and cache items of 2.2, 2.1.2, 2.2.22 (ES0592 names
  only Standby, where ES0644 also names Stop 2), 2.2.27, 2.3.2, 2.4.1, 2.5.1,
  2.10.3 and 2.12.2.
- `data/st/stm32wba/revisions-stm32wba52-55.yaml` comes from Table 2: A with
  REV_ID 0x1000 and B with 0x2000.

## Status for STM32WBA62/63/64/65 (ES0644)

- `data/st/stm32wba/errata-es0644.yaml` holds the 37 limitations of ES0644
  Rev 4 (23 June 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES0644 prints the same section as ES0661, ES0656, ES0569,
  ES0596, ES0587 or ES0639, that summary was reused after reading both; the
  21 system and radio items (2.2.1 to 2.2.19, 2.3.1, 2.3.2) are new.
- 2.2.9 (LSI-clocked RTC stops after an NRST reset): the extracted workaround
  reads "Use as the clock for RTC" with the clock's name missing, so the
  record's workaround is unverified (ST record budget 24/25 to 25/26).
- `data/st/stm32wba/revisions-stm32wba62-65.yaml`: Table 2 lists revision Z
  with 0x1001 under a column headed DIE_ID whose note calls it REV_ID[15:0].
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-141)
  while agent A was idle, for A to review.

## Status for STM32G534/G544 (ES0657)

- `data/st/stm32g5/errata-es0657.yaml` holds the 37 limitations of ES0657
  Rev 1 (28 October 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Every section but 2.2.1 reads as the same section of ES0656, so
  that summary was reused after reading both; 2.2.1 names this group's 64-
  and 128-Kbyte flash sizes. 2.2.4 is marked "-" for Rev. Z (fixed in Z).
- `data/st/stm32g5/revisions-stm32g534-544.yaml`: Table 2 lists A
  (REV_ID 0x1000) and Z (0x1001) for both lines.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-140)
  while agent A was idle, for A to review.

## Status for STM32G553/G554/G563/G564 (ES0656)

- `data/st/stm32g5/errata-es0656.yaml` holds the 52 limitations of ES0656
  Rev 1 (28 October 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Table 3 has the columns Rev. A and Rev. Z; the five items marked
  "-" for Rev. Z (2.2.4, 2.2.7, 2.3.1, 2.3.3, 2.8.1) list revision A with Z as
  fixed-in revision. Where ES0656 prints the same section as ES0661, ES0569,
  ES0678 or ES0548, that summary was reused after reading both; the other 30
  items are new. Section 2.4 (OCTOSPI) is empty, and there is no
  documentation errata.
- `data/st/stm32g5/revisions-stm32g553-554-564.yaml`: Table 2 lists A
  (REV_ID 0x1000) and Z (0x1001) for STM32G564/G554/G553.
- `data/st/stm32g5/revisions-stm32g563.yaml`: Table 2 does not list
  STM32G563, so its map names A and Z from Table 3 with no id_value and
  `revisions` unverified (ST map budget 11 to 12).
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-139)
  while agent A was idle, for A to review.

## Status for STM32N6xxxx (ES0620)

- `data/st/stm32n6/errata-es0620.yaml` holds the 71 limitations of ES0620
  Rev 5 (7 August 2026), read on 2026-12-14 through a web text extractor.
  Table 3 has three columns, Rev. Z, B and X. The documentation errata 2.2.23
  to 2.2.29 have no record.
- 29 sections print the same text and status as ES0596, ES0656, ES0626,
  ES0677 or ES0392 sections and reuse those summaries; the generator asserts
  each status. The other 42 (core, system, boot ROM, FMC, four XSPI items,
  ADC 2.6.1, LTDC, LPTIM4, USBPHYC, UCPD Rp drift and the six ETH items) are
  written from ES0620.
- 2.2.5 and 2.2.16 are "N" for Z and "A" for B and X; their status is
  available and the summary says Z has no workaround.
- `data/st/stm32n6/revisions-stm32n6.yaml` lists Z, B and X, all with REV_ID
  0x1000: the rendered Table 2 (checked 2026-12-14) shows one merged cell,
  which matches 2.2.5 (DBGMCU_IDCODE does not change between revisions).

## Status for STM32C5A3/C593/C591 (ES0677)

- `data/st/stm32c5/errata-es0677.yaml` holds the 28 limitations of ES0677
  Rev 2 (8 December 2026), read on 2026-12-14 through a web text extractor.
  Table 3 has one column, Rev. Z. The documentation erratum 2.6.1 (SAES) has
  no record.
- 21 sections print the same text and status as ES0661 (STM32C551/C552/C562)
  and 2.8.2 the same as ES0656 2.12.2; those summaries are reused and the
  generator asserts each status. 2.2.4 and 2.2.5 (ETH at 144 MHz), 2.2.6
  (VREFINT_CAL taken at 3.0 V) and the XSPI items 2.3.1 to 2.3.3 are new.
- `data/st/stm32c5/revisions-stm32c5a3-591-593.yaml` comes from Table 2:
  revision Z with DIE_ID 0x45A. Table 2 prints no REV_ID, so the revision has
  no id_value and is marked unverified.

## Status for STM32C551/C552/C562 (ES0661)

- `data/st/stm32c5/errata-es0661.yaml` holds the 23 limitations of ES0661
  Rev 1 (5 February 2026), Table 3, read on 2026-12-14 through a web text
  extractor. Where ES0661 prints the same section as a sheet already here,
  that summary was reused after reading both; 2.1.1 (written without a core
  name), 2.2.1, 2.2.3 and the ADC items 2.3.1 to 2.3.3 are new. Section 2.6.2
  is in the body only and has no record.
- `data/st/stm32c5/revisions-stm32c551-562.yaml`: Table 2 lists revision Y
  with DIE_ID 0x44E and no REV_ID, so Y has no id_value and `revisions` is
  unverified (ST map budget 10 to 11).
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-138)
  while agent A was idle, for A to review.

## Status for STM32F328C8 (ES0260)

- `data/st/stm32f3/errata-es0260.yaml` holds the 29 limitations of ES0260
  Rev 9 (26 August 2021), read on 2026-12-14 through a web text extractor.
  Sections 2.1.1 to 2.7.1 read as in ES0246 Rev 8 (STM32F303x6/x8, same date)
  and reuse those summaries. Table 2 marks 2.6.1 (USART1 clock) and 2.6.2
  (smartcard NACK) N where ES0246 marks them A, so those two records say no
  workaround.
- Older "Summary of silicon limitations" table (Table 2), one column (Rev. Z).
- `data/st/stm32f3/revisions-stm32f328.yaml` lists revision Z. The sheet
  prints no REV_ID; RM0316 Rev 10 section 33.6.1 gives REV_ID 0x1001 for
  revision Z of DEV_ID 0x438, kept in `id_value_source` (P22, A-025).
- Written by agent B (B-174), for A to review.

## Status for STM32F358xC (ES0232)

- `data/st/stm32f3/errata-es0232.yaml` holds the 37 limitations of ES0232
  Rev 6 (24 March 2022), read on 2026-12-14 through a web text extractor.
  ES0232 lists the same 37 limitations as ES0204 Rev 11 (STM32F303xB/C, same
  date), with the same section numbers, statuses and revision columns, and
  reuses those summaries. 2.2.2 (SRAM A + 0x4000) is Rev. Z only.
- "Summary of device limitations" table, columns Z, Y and 1.
- `data/st/stm32f3/revisions-stm32f358.yaml` lists Z (REV_ID 0x1001) and Y
  and 1 (both 0x1003), as Table 2 prints them.
- Written by agent B (B-173), for A to review.

## Status for STM32F378xx (ES0230)

- `data/st/stm32f3/errata-es0230.yaml` holds the 30 limitations of ES0230
  Rev 4 (8 December 2016), read on 2026-12-14 through a web text extractor.
  ES0230 was split from ES0189 in ES0189 Rev 3; its sections 2.1.1 to 2.10.1
  read the same as ES0189's, with the same numbers and statuses, and reuse
  those summaries. ES0189 2.11.1 (F373Cx VREFINT calibration) is not in it.
- Older "Summary of silicon limitations" table, one column (Rev. B).
- `data/st/stm32f3/revisions-stm32f378.yaml` lists revision B. The sheet
  prints no REV_ID; RM0313 Rev 7 section 31.6.1 gives REV_ID 0x2000 for
  revision B of DEV_ID 0x432, kept in `id_value_source` (P22, A-025).
- Written by agent B (B-172), for A to review.

## Status for STM32F373xx (ES0189)

- `data/st/stm32f3/errata-es0189.yaml` holds the 31 limitations of ES0189
  Rev 6 (7 December 2016), read on 2026-12-14 through a web text extractor.
  22 sections read as in ES0258, ES0204, ES0247 or ES0334 (bxCAN) and reuse
  those summaries; 2.1.2, 2.3.1, 2.3.2 (SDADC), 2.4.2, 2.4.5, 2.4.6, 2.5.5,
  2.7.1 (TSC) and 2.11.1 are new, as their status or wording differs.
- The summary table is the older "Summary of silicon limitations" layout
  (Table 4), read by `_old_limitations`, with one column (Rev. B). Table 3
  Cortex-M4 items have no record.
- `data/st/stm32f3/revisions-stm32f373.yaml` lists revision B. The sheet
  prints no REV_ID; RM0313 Rev 7 section 31.6.1 gives REV_ID 0x2000 for
  revision B of DEV_ID 0x432, kept in `id_value_source` (P22, A-025).
- STM32F378xx moved to its own sheet (ES0230) in Rev 3, so it is not here.
- Written by agent B (B-171), for A to review.

## Status for STM32F303xD/xE (ES0261)

- `data/st/stm32f3/errata-es0261.yaml` holds the 29 limitations of ES0261
  Rev 5 (18 December 2018), read on 2026-12-14 through a web text extractor.
  22 sections read as in ES0258 or ES0204 and reuse those summaries; 2.1.2,
  2.3, 2.4.1, 2.8.1 and 2.10.1 to 2.10.3 are new.
- The summary table is the older "Summary of silicon limitations" layout
  (Table 4), read by `_old_limitations`, with one column (Rev. Y). Section 2.3
  (comparators have no window mode) has no 2.x.y number, so the reader finds
  no row for it and its revisions are unverified (ST record budget 29 to 30).
  2.8.1 is marked A in the table but its text says there is no workaround, so
  it carries `no-steps-in-source`. Table 3 Cortex-M4 items have no record.
- `data/st/stm32f3/revisions-stm32f303de.yaml` lists revision Y. The sheet
  prints no REV_ID; RM0316 Rev 10 section 33.6.1 gives REV_ID 0x1003 for
  revision Y of DEV_ID 0x446, kept in `id_value_source` (P22, A-025).
- Written by agent B (B-169), for A to review.

## Status for STM32F303x6/x8 (ES0246)

- `data/st/stm32f3/errata-es0246.yaml` holds the 30 limitations of ES0246
  Rev 8 (26 August 2021), read on 2026-12-14 through a web text extractor.
  Sections 2.1 to 2.7 read as in ES0258; 2.8.1 is the comparator's VREFINT
  scaler start-up time. 2.6.2 and 2.8.1 are marked A in the summary table but
  print "None." as workaround, so they carry `no-steps-in-source`.
- The summary table is the older "Summary of silicon limitations" layout,
  read by `_old_limitations`. Section 1 Cortex-M4 items have no record.
- `data/st/stm32f3/revisions-stm32f303x68.yaml` lists revision Z. The sheet
  prints no REV_ID; RM0316 Rev 10 section 33.6.1 gives REV_ID 0x1001 for
  revision Z of DEV_ID 0x438, kept in `id_value_source` (P22, A-025).
- Written by agent B (B-132); an untracked drafting script wrote the file, and
  the YAML is the data.

## Status for STM32F334x4/x6/x8 (ES0258)

- `data/st/stm32f3/errata-es0258.yaml` holds the 30 limitations of ES0258
  Rev 8 (26 August 2021), read on 2026-12-14 through a web text extractor.
  Each summary was written from ES0258's own text.
- This older sheet calls its summary table "Table 4. Summary of silicon
  limitations", with one column (Rev. Z) and rows such as "Section 2.1.1:
  <title>". `st_table.limitations` reads that layout with
  `_old_limitations` (B-131). The Cortex-M4 core limitations of section 1 are
  not in that table and have no record.
- `data/st/stm32f3/revisions-stm32f334.yaml` lists revision Z from Table 1;
  the sheet prints no REV_ID value, so `id_value` is null and `revisions` is
  unverified (ST map budget 8 to 9).
- Written by agent B (B-131); an untracked drafting script wrote the file, and
  the YAML is the data.

## Status for STM32F302x6/STM32F302x8 (ES0247)

- `data/st/stm32f3/errata-es0247.yaml` holds the 39 limitations of ES0247
  Rev 8 (28 February 2019), Table 3, read on 2026-12-14 through a web text
  extractor. Every summary was written from ES0247's own text: several titles
  match ES0231 or ES0292 but differ in status or detail (2.1.1 has a
  workaround here, the VREFINT date code is 648, 2.9.1 has none).
- Table 3 has one column, Rev. Z, so no record has a fixed-in revision.
- `data/st/stm32f3/revisions-stm32f302x68.yaml` comes from Table 2: Z 0x1001.
- Documentation errata in Table 4 have no record. Written by agent B (B-129);
  an untracked drafting script wrote the file, and the YAML is the data.

## Status for STM32F302xB/C (ES0231)

- `data/st/stm32f3/errata-es0231.yaml` holds the 36 limitations of ES0231
  Rev 6 (24 March 2022), Table 3, read on 2026-12-14 through a web text
  extractor. The sheet lists the limitations of ES0204 (STM32F303xB/C) except
  the CCM RAM one (ES0204 2.2.5), with the same section numbers and statuses,
  so the summaries reuse the ES0204 text after a check against ES0231's own
  sections. 2.2.2 (SRAM read at A + 0x4000) is limited to Z and fixed in Y.
- `data/st/stm32f3/revisions-stm32f302bc.yaml` comes from Table 2: Z is
  0x1001, and Y and 1 both print 0x1003.
- Written by agent B (B-122); an untracked drafting script wrote the file, and
  the YAML is the data.

## Status for STM32F76xxx/STM32F77xxx (ES0334)

- `data/st/stm32f7/errata-es0334.yaml` holds the 65 limitations of ES0334
  Rev 9 (14 December 2022), Table 3, read on 2026-12-14 through a web text
  extractor; the summaries are new. Table 3's columns are A, Z and 1. Three
  rows (2.2.3 LSE drive on TFBGA216, 2.2.4 DTCM in Sleep, 2.21.6 RMII RXD0)
  are marked for A only, with Z and 1 not applicable, so their records have
  `fixed_in_revision: Z`.
- The eight documentation errata of Table 4 (2.3.2, 2.9.1, 2.9.2, 2.10.4,
  2.12.5, 2.13.2, 2.15.4, 2.16.1) have no record. The core record cites Arm
  1259864.
- `data/st/stm32f7/revisions-stm32f76x-77x.yaml` comes from Table 2: A is
  0x1000, and Z and 1 both print 0x1001.
- Part patterns follow Table 1: STM32F768A and STM32F778A exist only as the
  AI part, so their patterns are `STM32F768Ax` and `STM32F778Ax`.
- Written by agent B (A-012, B-121); an untracked drafting script wrote the
  file, and the YAML is the data.

## Status for STM32L05xxx/STM32L06xxx (ES0251)

- `data/st/stm32l0/errata-es0251.yaml` holds the 72 limitations of ES0251
  Rev 6 (12 August 2024), Table 3, read on 2026-12-14 through a web text
  extractor. 62 sections read the same as in ES0292 and reuse those
  summaries, 2.11.7 (tamper edge before enabling) reuses the ES0322 summary,
  and 2.1.1 (reset in Stop with HSI16 wake-up clock), 2.1.2 (read protection
  level 1), 2.1.3 (LSE bypass in Standby), 2.2.1 (byte writes to OTYPER),
  2.2.2 (PA4/PA5 on COMP2 minus), 2.2.3 (PB13/PB14 output speed), 2.2.4
  (PB6/PB7 AF1 with LCD), 2.4.5 (ADC curve at VREF+/2) and 2.4.6 (first ADC
  conversion after a long gap) are new.
- Table 3 has four columns, Rev. A, Rev. Z, Rev. Y and Rev. "1, P, Q, X"; a
  row fixed in the last column is recorded as fixed in 1.
- `data/st/stm32l0/revisions-stm32l05x-06x.yaml` comes from Table 2, one
  reference cell for all five lines: A 0x1000, Z 0x1008, Y 0x1018, and 1, P,
  Q and X all 0x1038.
- Documentation errata in Table 4 have no record. Written by agent B (B-128);
  an untracked drafting script wrote the file, and the YAML is the data.

## Status for STM32L011xx/STM32L021xx (ES0332)

- `data/st/stm32l0/errata-es0332.yaml` holds the 46 limitations of ES0332
  Rev 6 (1 August 2024), Table 3, read on 2026-12-14 through a web text
  extractor. 41 sections read the same as in ES0292 and reuse those summaries;
  2.1.5 (bootloader on SPI1, TSSOP14), 2.8.1 (IWDG reset), 2.11.6 (USART2 RX
  on DMA channel 3), 2.12.1 (LPUART1 RX on DMA channel 5) and 2.13.3 (SPI
  last bit, no I2S on these parts) are new.
- Table 3 has two columns, Rev. A and Rev. "1, Z". 2.11.6 sits among the
  RTC rows of Table 3 but under USART in the body; the record follows the body.
- Table 2 gives revision A (0x1000) to STM32L011x3/4 and revisions 1 and Z
  (both 0x1008) to STM32L021x4, each reference cell covering its own row
  (A-016). So there are two maps, `revisions-stm32l011.yaml` and
  `revisions-stm32l021.yaml`, and Table 3's two columns are part groups
  (`PART_COLUMNS` in `st_table.py`): 2.1.2, 2.1.3 and 2.8.1, marked only
  under Rev. A, are listed for STM32L011xx alone with no fixed-in revision.
  Nothing is unverified (B-130).
- Documentation errata in Table 4 have no record. Written by agent B (B-127);
  an untracked drafting script wrote the file, and the YAML is the data.

## Status for the STM32L100 value line (ES0578)

- ES0578 Rev 1 (29 March 2022), read on 2026-12-14 through a web text
  extractor, covers three part groups, each with one revision: STM32L100x6/8/B
  (V, 0x1078), STM32L100RC (V, 0x10F8) and STM32L100x6/8/B-A (Y, 0x1038).
  Table 3 has one status column per group (`PART_COLUMNS` in `st_table.py`).
- `data/st/stm32l100/errata-es0578.yaml` holds 67 records for STM32L100x6/8/B
  and STM32L100RC, and `data/st/stm32l100a/errata-es0578.yaml` 54 records for
  the "-A" parts: each of the 68 sections gives one record per family for the
  columns Table 3 marks. A record names only the parts of its marked columns,
  so 2.2.7 (RDP mass erase) and 2.2.8 (data EEPROM
  cycling) name STM32L100RC alone and 2.9.6 (20 bytes of
  backup registers) exists for the "-A" parts only. No revision is fixed-in.
- The "-A" part numbers start with the others, so they use family
  `stm32l100a`, as ES0224 does.
- Every section reads the same as ES0125, ES0240 (2.2.7, 2.2.9, 2.2.10,
  2.3.2), ES0241 (2.6.1, OPAMP trimming) or ES0224 (2.2.8, 2.9.6) and reuses
  that summary; the RCC cross-reference of 2.11.10 is renumbered. The
  documentation errata of Table 4 (2.2.2, 2.4.2, 2.7.2, 2.12.7, 2.13.1) get
  no record.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-168)
  while agent A was idle, for A to review.

## Status for STM32L15xxE, STM32L15xVD-X and STM32L162xE/VD-X (ES0242)

- `data/st/stm32l1e/errata-es0242.yaml` holds the 62 limitations of ES0242
  Rev 7 (12 August 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has two status columns: Rev. A and Rev. 1,Z.
- 60 sections read the same as ES0240 or ES0224 (2.2.7, data EEPROM
  endurance) and reuse those summaries, with section cross-references
  renumbered; the generator asserts each status. 2.2.4 (interrupted STRD
  during erase or program) and 2.6.1 (LCD_SEG2 and LCD_SEG5 injection, about
  1 mA, without the SEG21 of ES0240) are new. The documentation errata of
  Table 4 (2.4.2, 2.7.2, 2.12.7, 2.13.1) get no record.
- As in ES0240, the workaround printed under 2.11.10 repeats the RCC steps
  (2.2.6 here); Table 3 marks it "N".
- `data/st/stm32l1e/revisions-stm32l15xxe.yaml` comes from Table 2: A 0x1000,
  and 1 and Z sharing 0x1008 in DBG_IDCODE.
- The parts are the 14 of Table 1. ES0240's "STM32L151VD" is a prefix of
  "STM32L151VD-X", so these files use family `stm32l1e` and the two maps do
  not claim each other's records.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-167)
  while agent A was idle, for A to review.

## Status for STM32L15xxC and STM32L162xC (ES0241)

- `data/st/stm32l1c/errata-es0241.yaml` holds the 66 limitations of ES0241
  Rev 6 (2 August 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has four status columns: Rev. A,Z, Rev. Y, Rev. X,W and Rev. 1,V.
- 61 sections read the same as ES0240, ES0224 (2.2.4, data EEPROM endurance)
  or ES0125 (2.14.6, USB pull-up) and reuse those summaries, with the RCC
  cross-reference of 2.12.10 renumbered; the generator asserts each status.
  2.2.2 (range 3), 2.2.3 (ESD rating), 2.2.7 (BOOT0 ESD), 2.5.1 (ADC
  accuracy) and 2.7.1 (OPAMP trimming) are new. The documentation errata of
  Table 4 (2.2.5, 2.2.10, 2.4.2, 2.8.2, 2.13.7, 2.14.1) get no record.
- `data/st/stm32l1c/revisions-stm32l15xxc.yaml` comes from Table 2: A 0x1000,
  Z 0x1008, Y 0x1018, X 0x1038, W 0x1078, and 1 and V sharing 0x10F8.
- The parts are the 10 of Table 1 (CC, RC, UC, VC). "STM32L151RC" is a prefix
  of ES0240's "STM32L151RC-A", so these files use family `stm32l1c` and the
  two maps do not claim each other's records. A query that writes the "-A"
  after the package code (for example "STM32L151RCT6-A") finds this group,
  not ES0240's.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-166)
  while agent A was idle, for A to review.

## Status for STM32L15xxC/D/C-A and STM32L162xC/D/C-A (ES0240)

- `data/st/stm32l1/errata-es0240.yaml` holds the 75 limitations of ES0240
  Rev 6 (12 August 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has four status columns: Rev. A, Rev. Z, Rev. Y and Rev. 1,X. A
  "-" after the last affected column gives the next revision as fixed-in;
  for the last column the fixed-in revision is X, which every part has.
- 63 sections read the same as ES0224 (the "-A" STM32L151/L152x6/8/B),
  ES0125 (2.3.1) or ES0182 (FSMC 2.2.13 and 2.2.14, SDIO 2.5.2 to 2.5.4) and
  reuse those summaries, with section cross-references renumbered; the
  generator asserts each status. The other 12 are new. Table 3 marks SDIO
  2.5.1 "A" (the sheet's advice is to handle overrun and underrun in
  software), where ES0182 marks the same limitation "N", so it is a new record.
  The documentation errata of Table 4 (2.2.2, 2.4.2, 2.8.2, 2.13.7, 2.14.1)
  get no record.
- As in ES0224, the workaround printed under 2.12.10 repeats the RCC steps
  (2.2.10 here); Table 3 marks it "N".
- `data/st/stm32l1/revisions-stm32l15xxcd.yaml` comes from Table 2, read from
  the rendered page on 2026-12-14: A 0x1000, Z 0x1008, Y 0x1018 and X 0x1038
  for every group; marking 1 is 0x10F8 on the C parts and 0x1038 (as X) on
  the D and C-A parts. Table 3 shares one column for X and 1, so a 0x1038
  read gives the same status either way. The map has no unverified field.
- Part numbers are the 24 of Table 1, the C-A ones with their "-A" suffix.
  None overlaps the ES0125 patterns, so both maps share family `stm32l1`.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-165)
  while agent A was idle, for A to review.

## Status for STM32L151x6/8/B and STM32L152x6/8/B (ES0125)

- `data/st/stm32l1/errata-es0125.yaml` holds the 71 limitations of ES0125
  Rev 16 (12 August 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has four status columns: Rev. A,Y, Rev. X, Rev. W and Rev. 1,V. A
  "-" after the last affected column gives the next revision as fixed-in;
  2.2.11 (HSEBYP reset value) is "-" for A,Y and X and present from W on.
- 57 sections read the same as ES0224 (the "-A" parts), ES096 (2.12.12) or
  ES0322 (2.10.5) and reuse those summaries, with section cross-references
  renumbered; the generator asserts each status. The other 14 are new. The
  documentation errata of Table 4 (2.2.5, 2.2.7, 2.4.2, 2.7.2, 2.12.7,
  2.13.1) get no record; the Rev 16 history says 2.2.7 was deleted although
  Table 4 still lists it.
- As in ES0224, the workaround printed under 2.11.10 repeats the RCC steps
  (2.2.12 here); Table 3 marks it "N".
- `data/st/stm32l1/revisions-stm32l151-152.yaml` comes from Table 2: A 0x1000,
  Y 0x1008, X 0x1018, W 0x1038, and 1 and V sharing 0x1078 in DBG_IDCODE.
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-164)
  while agent A was idle, for A to review.

## Status for STM32L151x6/8/B-A and STM32L152x6/8/B-A (ES0224)

- `data/st/stm32l1a/errata-es0224.yaml` holds the 59 limitations of ES0224
  Rev 10 (12 August 2024), read on 2026-12-14 through a web text extractor.
  Table 3 has two status columns, Rev. A,Z and Rev. 1,Y; 2.2.1 and 2.2.3 are
  "-" in the second, so they are fixed in revision 1.
- 45 sections read the same as sections of ES096, ES0322, ES0292 or ES0223
  and reuse those summaries; the generator asserts each status. The other 14
  are new. The documentation errata of Table 4 (2.4.2, 2.6.2, 2.11.7,
  2.12.1) get no record.
- The workaround printed under 2.10.10 repeats the RCC clock-enable steps of
  2.2.4; Table 3 marks 2.10.10 "N", so the record has no steps.
- `data/st/stm32l1a/revisions-stm32l151a-152a.yaml` comes from Table 2: A
  0x1000, Z 0x1018, and 1 and Y sharing 0x1038 in DBG_IDCODE.
- Part numbers keep the sheet's "-A" suffix. The STM32L151/L152 parts without
  it are another device (ES0125, family `stm32l1`); these files use the family
  `stm32l1a` so the two revision maps, whose patterns differ only in the
  suffix, do not claim each other's records (B-164).
- Not in the STM32F3/F7/L0/WB55 share of A-012; written by agent B (B-163)
  while agent A was idle, for A to review.

## Status for STM32L031xx/STM32L041xx (ES0322)

- `data/st/stm32l0/errata-es0322.yaml` holds the 60 limitations of ES0322
  Rev 5 (1 August 2024), Table 3, read on 2026-12-14 through a web text
  extractor. 55 sections read the same as in ES0292 (STM32L07x/L08x) and reuse
  those summaries; 2.1.7 (SRAM limited to 4 Kbytes), 2.1.9 (EEPROM on in
  Standby), 2.2.1 (no hysteresis on PH0/PH1, LQFP48), 2.2.2 (TIM2/TIM21
  functions missing on PA8, PB6, PA11) and 2.9.7 (tamper edge before enabling)
  are new.
- Table 3 has three columns: Rev. A, Rev. B and Rev. "Y, 1, X". Eight rows are
  fixed in B and two (2.1.4, 2.1.6) in the third column, recorded as fixed in
  Y, its first marking.
- `data/st/stm32l0/revisions-stm32l031-041.yaml` comes from Table 2: A 0x1000,
  B 0x2000, Y 0x2008, and 1 and X both 0x2018. No `device_id` is set.
- Documentation errata in Table 4 have no record. Written by agent B (B-126);
  an untracked drafting script wrote the file, and the YAML is the data.

## Status for STM32L07xxx/STM32L08xxx (ES0292)

- `data/st/stm32l0/errata-es0292.yaml` holds the 69 limitations of ES0292
  Rev 8 (12 August 2024), Table 3, read on 2026-12-14 through a web text
  extractor. Where a section reads the same as in an STM32F0, STM32G0, STM32F7
  or STM32WB sheet already in the repository, the record follows that wording
  after a check against ES0292's own section; the rest are new.
- Table 3 has three columns: Rev. A, Rev. B and Rev. "1, P, Q, Z". Seven rows
  are fixed in B and three (2.1.4, 2.1.6, 2.1.8) in the third column, whose
  first marking, 1, is the `fixed_in_revision`.
- `data/st/stm32l0/revisions-stm32l07x-08x.yaml` comes from Table 2: A 0x1000,
  B 0x2000, and 1, P, Q and Z all 0x2008. No `device_id` is set.
- 2.2.2 (pins blocked by the LCD) names PD4 in its text but not in its title;
  the record follows the text. Documentation errata in Table 4 have no record.
- Written by agent B (A-012, B-125); an untracked drafting script wrote the
  file, and the YAML is the data.

## Status for STM32WB55xx/STM32WB35Cx (ES0394)

- `data/st/stm32wb/errata-es0394.yaml` holds the 75 limitations of ES0394
  Rev 18 (23 April 2026), Table 3, read on 2026-12-14 through a web text
  extractor; the summaries are new, except the Cortex-M4 core items (Arm
  752770, 776924, 838869), which follow the wording of the other M4 sheets.
- Table 3 has four columns: STM32WB55 revisions Y and X, and STM32WB35
  revisions A and X. A record lists the part group of each marked column
  (STM32WB55Cx/Rx/Vx, STM32WB35Cx) and the revisions of those columns. Eight
  rows are marked for STM32WB55 only. 2.2.19 and 2.2.20 are marked for
  STM32WB55 revision Y only and 2.2.21 for the first revision of both lines,
  so those records have `fixed_in_revision: X`.
- `revisions-stm32wb55.yaml` (Y 0x2001, X 0x2003) and
  `revisions-stm32wb35.yaml` (A 0x2001, X 0x2003) come from Table 2. No
  `device_id` is set.
- The documentation errata of Table 4 (2.13.4, 2.17.1) have no record. 2.2.24
  (SMPS current surge) has `impact: hardware_damage`, because the sheet says
  the surge can destroy the device.
- Written by agent B (A-012, B-123); an untracked drafting script wrote the
  file, and the YAML is the data.

## Status for STM32G431xx (ES0431)

- `data/st/stm32g4/errata-es0431.yaml` holds all 62 limitations of ES0431
  Rev 10 (2 November 2026), Table 3, read on 2026-12-13. The summaries are
  new except the three Arm core errata, which reuse the ES0182 text. STM32G441xx
  is covered by the same sheet but not recorded.
- Section 2.6.1 (comparator offset) is listed in Table 3 for revisions Z and
  Y, while the revision history says it was removed in sheet revision 5; the
  record follows Table 3 and marks its revisions unverified.
- `data/st/stm32g4/revisions-stm32g431.yaml` comes from Table 2: Z 0x2001,
  Y 0x2002, X 0x2003. No `device_id` is set.
- `schema/peripherals.yaml` gains `opamp` and `ucpd`, and the synonyms
  `dmamux` (dma), `lptim` (timer), `lpuart` (usart) and `tamp` (rtc).

## Status for STM32G474xx (ES0430)

- `data/st/stm32g4/errata-es0430.yaml` holds all 73 limitations of ES0430
  Rev 10 (2 November 2026), Table 3, read on 2026-12-13. Sections shared with
  ES0431 reuse its summaries after both were read (the OPAMP and ADC accuracy
  items name the larger G474 sets); the data cache, FMC, QUADSPI, VREFBUF and
  HRTIM items are new. The sheet also covers STM32G471, G473, G483 and G484,
  whose peripheral sets differ; only STM32G474xx is recorded.
- `data/st/stm32g4/revisions-stm32g474.yaml` comes from Table 2: Z 0x2001,
  Y 0x2002, X 0x2003, the same values as STM32G431xx. No `device_id` is set.
- `schema/peripherals.yaml` gains `vrefbuf` and the synonym `hrtim` (timer).

## Status for STM32L476xx/STM32L486xx (ES0250)

- `data/st/stm32l4/errata-es0250.yaml` holds all 132 limitations of ES0250
  Rev 13 (26 May 2025), Table 3, read from the PDF on 2026-12-13. Affected
  revisions and workaround status follow the table's columns 3 and 4; the
  documentation errata of Table 4 have no record. The sheet does not limit any
  section to some of its lines. 2.1.1 to 2.1.3 are the Cortex-M4 core errata
  also in ES0431 and reuse those summaries.
- 2.5.5 (FMC NOR/PSRAM write protocol) is marked A in Table 3 but its section
  says "None"; the record keeps the table's status and marks `workaround`
  unverified.
- ES0250 also covers STM32L471xx and STM32L475xx, which exist only in revision
  4; only STM32L476xx and STM32L486xx (revisions 3 and 4) are recorded.
- `data/st/stm32l4/revisions-stm32l476.yaml` comes from Table 2: 3 is 0x1003,
  4 is 0x1007. No `device_id` is set.
- `schema/peripherals.yaml` gains `dfsdm`, `firewall`, `sai` and `swpmi`, and
  the synonym `tsc` (touch).

## Status for STM32H745/H747/H755/H757 (ES0445)

- `data/st/stm32h7/errata-es0445.yaml` holds all 116 limitations of ES0445
  Rev 7 (30 October 2026), Table 3, read from the PDF on 2026-12-13. Table 3
  has one column ("T, U, V, 4, 5, 6"), so every record lists all six
  revisions. The documentation errata of Table 4 have no record.
- 105 sections have the same text as an ES0392 section; their records reuse
  the ES0392 summary with the ES0445 section number (`gen/st/es0445_map.txt`
  in the working copy lists the pairs). The Cortex-M4 core (2.2.x), the
  Cortex-M4 FMC access (2.3.14), DSI (2.14.x), 2.3.5 and 2.3.6 have their own
  summaries.
- 2.3.5 (no 480 MHz) names revisions Y, W, V and X, which ES0445 does not
  list; it follows Table 3 and marks `affected_silicon_revisions` unverified.
- 2.2.4 and 2.2.5 repeat 2.2.1 and 2.2.2 in the sheet itself; each has a record.
- 2.13.1 (LTDC) and 2.25.12 (Ethernet TSO header) have an empty description
  in Rev 7; their summaries come from the title and workaround.
- `data/st/stm32h7/revisions-stm32h745.yaml` comes from Table 2: U and V are
  0x2003, and T, 4, 5 and 6 are 0x2007. Revisions that share a REV_ID carry a
  note. No `device_id` is set.
- `schema/peripherals.yaml` gains `dsi`, with the synonym `dsihost`.

## Status for STM32H742/H743/H750/H753 (ES0392)

- `data/st/stm32h7/errata-es0392.yaml` holds all 158 limitations of ES0392
  Rev 16 (30 October 2026), Table 3, read from the PDF on 2026-12-13. Table 3
  groups revisions in three columns ("Y, W", "X", "T, V, 4, 5, 6"); a record
  lists every revision of each column the table marks. The documentation errata
  of Table 4 have no record. The sheet does not limit sections to some lines,
  so the four lines share every record.
- 2.2.21 (no 480 MHz) and 2.2.22 (no VDDLDO on TFBGA100) name fewer revisions
  in their text or revision history than Table 3 marks; they follow the table
  and mark `affected_silicon_revisions` unverified.
- 2.13.1 (LTDC) and 2.26.22 (Ethernet TSO header) have an empty description
  in Rev 16; their summaries come from the title and workaround.
- `data/st/stm32h7/revisions-stm32h743.yaml` comes from Table 2: Y and W are
  0x1003, X is 0x2001, V is 0x2003, and T, 4, 5 and 6 are 0x2007. Revisions
  that share a REV_ID carry a note. No `device_id` is set.
- `schema/peripherals.yaml` gains `dma2d` and `ltdc`, and the synonyms `mdma`
  and `bdma` (dma).

## Status for STM32F427xx/STM32F429xx (ES0206)

- `data/st/stm32f4/errata-es0206.yaml` holds all 95 limitations of ES0206
  Rev 24 (16 July 2026), Table 3, read on 2026-12-13. Eighty of them match
  ES0182 sections and reuse those summaries after both texts were read, with
  five workarounds or descriptions reworded where ES0206 differs; the other
  15 (over-drive and 1.7 V supply limits, PA12 and flash bank 2, the
  dual-bank cache, and the FMC SDRAM and NAND items) are new. STM32F437xx and
  STM32F439xx are covered by the same sheet but not recorded.
- The PA12 item (2.2.14) names only the 1 MB and 2 MB sizes (xG, xI), as the
  sheet does.
- The documentation errata in Table 4 (2.2.16, 2.3.10, 2.7.2) have no record.
- `data/st/stm32f4/revisions-stm32f427-429.yaml` comes from Table 2: A
  0x1000, Y 0x1003, 1 0x1007, 3 0x2001, and 4, 5 and B all 0x2003.
- The sheet is longer than a single read of the text extractor; the revision
  history at its end was read in a second pass.

## Status for STM32G071xx (ES0418)

- `data/st/stm32g0/errata-es0418.yaml` holds all 54 limitations of ES0418
  Rev 6 (2026-09-29), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Table 3 has three columns: Rev. B, Rev. Y/1/2 and Rev. X/3. Table 2 gives
  markings Y, 1 and 2 the REV_ID 0x2001 and X and 3 the REV_ID 0x2003 (B is
  0x2000), so `revisions-stm32g071.yaml` lists each marking with its shared
  value. No `device_id` is set.
- The documentation errata 2.2.10, 2.6.6, 2.11.4 and 2.12.3 are not in Table 3
  and have no record. Section 2.1 (Cortex-M0+) lists no erratum.

## Status for STM32U575xx/STM32U585xx (ES0499)

- `data/st/stm32u5/errata-es0499.yaml` holds all 99 limitations of ES0499
  Rev 12 (2026-06-24), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Table 3 has three columns: Rev. X, Rev. W and Rev. U, with REV_IDs 0x2001,
  0x3001 and 0x3007 from Table 2 (`revisions-stm32u575.yaml`). No `device_id`
  is set.
- Some Table 3 cells carry a footnote mark after a space (`N (3)`), which the
  table reader now accepts. Section 2.2.17 applies only to the STM32U575QII and
  STM32U585QII; the record says so in its summary and triggers.
- The documentation errata 2.2.23, 2.6.9, 2.6.15, 2.7.1, 2.8.3, 2.14.1 and
  2.15.1 are not in Table 3 and have no record.

## Status for STM32H562xx/STM32H563xx/STM32H573xx (ES0565)

- `data/st/stm32h5/errata-es0565.yaml` holds all 110 limitations of ES0565
  Rev 9 (2026-11-02), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row, including the partly affected revisions.
- Table 3 has four columns: Rev. A, Rev. Z, Rev. X and Rev. "W, 4". Table 2
  gives markings W and 4 the same REV_ID (0x100F), so
  `revisions-stm32h563.yaml` lists both with that value. No `device_id` is set.
- ES0565 marks a limitation fixed within a revision with cells such as `A/-`
  (2.2.19, 2.2.22, 2.2.35 to 2.2.40). The parser reads the status from the
  first letter, and those records list the revision in
  `partially_affected_revisions` with the condition ST gives (a system flash
  security package version or a date code) in `partially_affected_note`.
- The documentation errata 2.2.24, 2.4.3 and 2.9.1 are not in Table 3 and have
  no record.

## Status for STM32H503CB/EB/KB/RB (ES0561)

- `data/st/stm32h5/errata-es0561.yaml` holds all 57 limitations of ES0561
  Rev 6 (2026-04-03), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Table 3 has three columns, Rev. A, Rev. Z and Rev. Y, with REV_IDs 0x1000,
  0x1001 and 0x1002 from Table 2 (`revisions-stm32h503.yaml`). The four part
  numbers of Table 1 differ only in package, so the records use
  `STM32H503xB`. No `device_id` is set.
- Where ES0561 describes an erratum in the same words as ES0565, the record
  reuses the ES0565 summary. The documentation errata 2.2.15, 2.2.18 and
  2.2.20 are not in Table 3 and have no record.

## Status for STM32G031x4/x6/x8 (ES0487)

- `data/st/stm32g0/errata-es0487.yaml` holds all 46 limitations of ES0487
  Rev 7 (2026-09-29), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Table 3 has three columns, Rev. Z/3, Rev. Y/4 and Rev. X/6/5. Table 2 gives
  each group of markings one REV_ID (0x1001, 0x1003 and 0x1007), so the
  markings of a group share a value in `revisions-stm32g031.yaml`. No
  `device_id` is set.
- Where ES0487 describes an erratum in the same words as ES0418 (STM32G071),
  the record reuses the ES0418 summary. The documentation errata 2.2.10, 2.5.6,
  2.9.4 and 2.10.3 are not in Table 3 and have no record.

## Status for STM32U535xx/STM32U545xx (ES0587)

- `data/st/stm32u5/errata-es0587.yaml` holds all 60 limitations of ES0587
  Rev 6 (2026-07-01), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Table 3 has two columns, Rev. Z and Rev. Y, with REV_IDs 0x1001 and 0x1003
  from Table 2 (`revisions-stm32u535.yaml`). No `device_id` is set.
- Where ES0587 describes an erratum in the same words as ES0499 (STM32U575),
  the record reuses the ES0499 summary, with revision names changed to this
  sheet's. The documentation errata 2.2.3, 2.2.13, 2.5.3 and 2.11.1 are not in
  Table 3 and have no record.

## Status for STM32G0B1xB/xC/xE (ES0548)

- `data/st/stm32g0/errata-es0548.yaml` holds all 58 limitations of ES0548
  Rev 4 (2026-09-29), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Table 3 has three columns, Rev. A, Rev. Z/3 and Rev. Y/4. Table 2 gives A
  REV_ID 0x1000, Z and 3 0x1001, and Y and 4 0x1003
  (`revisions-stm32g0b1.yaml`). No `device_id` is set.
- Where ES0548 describes an erratum in the same words as ES0418, ES0487,
  ES0499 or ES0587, the record reuses that summary. The documentation errata
  2.2.8 and 2.12.3 are not in Table 3 and have no record.

## Status for STM32G070CB/KB/RB (ES0468) and STM32G0B0CE/KE/RE/VE (ES0547)

- `data/st/stm32g0/errata-es0468.yaml` holds all 41 limitations of ES0468
  Rev 6 and `errata-es0547.yaml` all 44 of ES0547 Rev 4 (both 2026-09-29),
  read from the PDFs themselves (SHA-256 in `sources/st.yaml`). These two
  sheets have no separate table of part numbers, so their summary of
  limitations is Table 2 and their documentation errata are in Table 3;
  `st_table.py` accepts either numbering. The cross-check confirms every row.
- ES0468's columns are Rev. B, Rev. Y/1/2 and Rev. X/3, with REV_IDs 0x2000,
  0x2001 and 0x2003 from Table 1 (`revisions-stm32g070.yaml`). ES0547's are
  Rev. A, Rev. Z/3 and Rev. Y/4, with 0x1000, 0x1001 and 0x1003
  (`revisions-stm32g0b0.yaml`). No `device_id` is set.
- Where a section reads the same as in ES0418, ES0487 or ES0548, the record
  reuses that summary and its steps. The RTC domain power-on reset erratum
  (ES0468 2.2.10, ES0547 2.2.9) lacks ES0418's Shutdown-mode check and has its
  own entry. Documentation errata (ES0468 2.2.9, 2.5.6, 2.8.4, 2.9.3; ES0547
  2.2.6, 2.10.3) have no record.

## Status for STM32H523/H533 (ES0621), STM32H543/H553 (ES0683) and STM32U59x/U5Ax (ES0553)

- `data/st/stm32h5/errata-es0621.yaml` holds all 84 limitations of ES0621
  Rev 3 (2026-01-05), `errata-es0683.yaml` all 45 of ES0683 Rev 1
  (2026-06-26) and `data/st/stm32u5/errata-es0553.yaml` all 78 of ES0553
  Rev 6 (2026-06-30), read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). Affected revisions and workaround status follow Table 3;
  the cross-check confirms every row.
- ES0621 and ES0683 have one column, Rev. A, REV_ID 0x1000
  (`revisions-stm32h523.yaml`, `revisions-stm32h543.yaml`). ES0553 has Rev. X
  (0x3001) and Rev. W (0x3003) (`revisions-stm32u59x.yaml`). No `device_id` is
  set.
- Where a section reads the same as in ES0565, ES0561 or ES0621 (for the H5
  sheets) or ES0499 or ES0587 (for ES0553), the record reuses that summary and
  its steps, with revision names restated where the earlier sheet's columns
  differ. HSPI errata in ES0553 use peripheral `qspi` and the tag `hspi`.
  Documentation errata (ES0621 2.4.13; ES0683 2.2.13, 2.2.14; ES0553 2.2.11,
  2.8.4) have no record.

## Status for STM32G081 (ES0412), STM32G061 (ES0546), STM32G0C1 (ES0549) and STM32U5F/U5G (ES0595)

- `data/st/stm32g0/errata-es0412.yaml` holds all 54 limitations of ES0412
  Rev 6, `errata-es0546.yaml` all 47 of ES0546 Rev 4 and `errata-es0549.yaml`
  all 58 of ES0549 Rev 4 (all three dated 2026-09-29);
  `data/st/stm32u5/errata-es0595.yaml` holds all 74 of ES0595 Rev 4
  (2026-07-01). They are read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). Affected revisions and workaround status follow Table 3;
  the cross-check confirms every row.
- Revision maps come from Table 2: ES0412 B (0x2000), Y/1/2 (0x2001), X/3
  (0x2003) in `revisions-stm32g081.yaml`; ES0546 A (0x1000), Z (0x1001), Y/1
  (0x1003) in `revisions-stm32g061.yaml`; ES0549 A (0x1000), Z/3 (0x1001), Y/4
  (0x1003) in `revisions-stm32g0c1.yaml`; ES0595 Z (0x1001) in
  `revisions-stm32u5fg.yaml`. No `device_id` is set. ES0595 names its parts
  only as STM32U5Fxxx and STM32U5Gxxx, and the map keeps those names.
- Where a section reads the same as in ES0418, ES0487 or ES0548 (for the G0
  sheets) or ES0553, ES0499 or ES0587 (for ES0595), the record reuses that
  summary and its steps. ES0546 2.2.7 (DBGMCU freeze-bit read-back) and 2.9.6
  (TIM2 outputs with OCREF_CLR on ETRF) and ES0595 2.4.6 (OCTOSPI skipped
  bytes) have their own entries. Documentation errata (ES0412 2.2.10, 2.6.6,
  2.8.1, 2.12.4, 2.13.3; ES0546 and ES0549 2.2.8, 2.8.1, 2.13.3; ES0595
  2.2.10, 2.7.4) have no record.

## Status for STM32G041 (ES0488) and STM32H5E/H5F (ES0639)

- `data/st/stm32g0/errata-es0488.yaml` holds all 46 limitations of ES0488
  Rev 7 (2026-10-01) and `data/st/stm32h5/errata-es0639.yaml` all 51 of ES0639
  Rev 1 (2026-02-19), read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). Affected revisions and workaround status follow Table 3;
  the cross-check confirms every row.
- Revision maps come from Table 2: ES0488 Z/3 (0x1001), Y/4 (0x1003), X/5/6
  (0x1007) in `revisions-stm32g041.yaml`; ES0639 A (0x1000) and Z (0x1001) in
  `revisions-stm32h5ef.yaml`, which keeps the sheet's part names STM32H5Exxx
  and STM32H5Fxxx. No `device_id` is set.
- ES0488 reuses the ES0487 (STM32G031) summaries, and ES0546 (STM32G061) for
  one section. ES0639 reuses ES0565, ES0621, ES0683 and ES0561 where the text
  is the same; 2.2.10 restates the flash stall time (about 240 µs) and 2.2.2
  drops ES0565's revision wording. Nine sections have new entries, among them
  the analog inputs clamped to VDD (2.2.9), the SRAM2 ECC address bit (2.2.12),
  the three-instance FDCAN RAM protection (2.2.13) and the OTG_HS errata.
  Documentation errata (ES0488 2.2.10, 2.5.6, 2.6.1, 2.10.4, 2.11.3; ES0639
  2.3.3) have no record.

## Status for STM32G030 (ES0486)

- `data/st/stm32g0/errata-es0486.yaml` holds all 41 limitations of ES0486
  Rev 7 (2026-10-01), read from the PDF itself (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- The revision map comes from Table 2: Z/3 (0x1001), Y/4 (0x1003), X/5/6
  (0x1007) in `revisions-stm32g030.yaml`. No `device_id` is set.
- Every limitation but 2.5.7 reads the same as in ES0468 (STM32G070), with the
  same section numbers, so those records reuse its summaries. In 2.5.7 the
  replacement offset table of this sheet revision has headings but no values,
  and the summary says so. Documentation errata (2.2.9, 2.5.6, 2.8.4, 2.9.3)
  have no record.

## Status for STM32G050 (ES0544) and STM32G051 (ES0545)

- `data/st/stm32g0/errata-es0544.yaml` holds all 40 limitations of ES0544
  Rev 4 and `data/st/stm32g0/errata-es0545.yaml` all 47 of ES0545 Rev 4 (both
  2026-10-05), read from the PDFs themselves (SHA-256 in `sources/st.yaml`).
  Affected revisions and workaround status follow Table 3; the cross-check
  confirms every row.
- Revision maps come from Table 2: A (0x1000), Z (0x1001), Y/1 (0x1003) in
  `revisions-stm32g050.yaml` and `revisions-stm32g051.yaml`. No `device_id` is
  set.
- Every limitation reads the same as in ES0546 (STM32G061), or for ES0544
  2.2.9 and 2.6.6 as in ES0468 (STM32G070), so the records reuse those
  summaries. Documentation errata (ES0544 2.2.7, 2.10.3; ES0545 2.2.8, 2.12.3)
  have no record.

## Status for STM32F070 (ES0291)

- `data/st/stm32f0/errata-es0291.yaml` holds all 45 limitations of ES0291
  Rev 4 (2020-12-03), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Documentation errata (2.4.2, 2.6.2, 2.9.4, 2.11.4,
  2.12.1) have no record.
- Table 3 of this sheet has one status column per part group, not per
  revision: STM32F070x6 (A, 1) and STM32F070xB (Y, 1, 2). The same marking
  means a different die in each group, so each group has its own revision map
  from Table 2: `revisions-stm32f070x6.yaml` (A/1, 0x1000) and
  `revisions-stm32f070xb.yaml` (Y/1/2, 0x2001).
- A record lists the part groups whose columns mark it, and the union of
  their revisions as affected; `fixed_in_revision` is left empty because no
  single revision order spans the groups. The loader accepts a revision
  named by at least one of the maps that cover the record's parts.
- `PART_COLUMNS` in `st_table.py` names the part group of each column, and
  the cross-check compares each record's parts, affected revisions and
  workaround status against the columns it selects, and reports a marked
  column that no record names.
- Limitations that read the same as in an existing sheet reuse its summary
  after a text comparison; the others have new summaries.

## Status for STM32F031 (ES0236) and STM32F051 (ES0202)

- `data/st/stm32f0/errata-es0236.yaml` holds all 51 limitations of ES0236
  Rev 5 and `data/st/stm32f0/errata-es0202.yaml` all 55 of ES0202 Rev 6 (both
  2020-11-27), read from the PDFs themselves (SHA-256 in `sources/st.yaml`).
  The cross-check confirms every Table 3 row.
- Table 3 of each sheet has a single column (A/1/2 for STM32F031, B/1/2 for
  STM32F051, one REV_ID each: 0x1000 and 0x2000), so every record lists all
  revisions and none has a fixed revision.
- Documentation errata in Table 4 have no record.
- ES0236 2.11.3 adds an I2S case to the delayed-SCK erratum (odd prescaler,
  APB at half the system clock), so its summary says so. Neither sheet has
  the SPI2 DMA remap sentence of the STM32F07x sheets.

## Status for STM32F042 (ES0243) and STM32F091 (ES0282)

- `data/st/stm32f0/errata-es0243.yaml` holds all 47 limitations of ES0243
  Rev 4 (2020-12-01) and `data/st/stm32f0/errata-es0282.yaml` all 44 of
  ES0282 Rev 4 (2020-12-02), read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). The cross-check confirms every Table 3 row.
- Table 3 of each sheet has a single column (A/1 for STM32F042, A for
  STM32F091, both REV_ID 0x1000), so every record lists all revisions and
  none has a fixed revision. Documentation errata in Table 4 have no record.
- Summaries are reused where the text matches a sheet already in the
  repository; neither sheet has the SPI2 DMA remap sentence.

## Status for STM32F030 (ES0219)

- `data/st/stm32f0/errata-es0219.yaml` holds all 47 limitations of ES0219
  Rev 6 (2024-03-27), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Documentation errata (2.3.2, 2.5.2, 2.8.4, 2.10.6) have
  no record.
- Like ES0291, Table 3 has one status column per part group: STM32F030x4
  (A, 1, 2), x6 (A, 1, 2), x8 (B, 1, 2) and xC (A, 1). Three revision maps
  come from Table 2: `revisions-stm32f030x4x6.yaml` (A/1/2 = 0x1000),
  `-x8.yaml` (B/1/2 = 0x2000) and `-xc.yaml` (A/1 = 0x1000).
- The three maps mark `id_source` unverified: ES0219 note 2 calls REV_ID
  bits 5:0 of a fuse read through BSEC, unlike every other STM32F0 sheet,
  which gives bits 15:0 of the DBGMCU_IDCODE register. The REV_ID values
  themselves are clear. The ST budget in
  `tests/query/test_unverified_budget.py` rises from 2 to 5 for this, as
  agent B asked in B-110.

## Status for STM32L431/L432/L433/L442/L443 (ES0318)

- `data/st/stm32l4/errata-es0318.yaml` holds all 86 limitations of ES0318
  Rev 11 (2024-12-06), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). The cross-check confirms every Table 3 row. Rev 11 is
  the first revision that names STM32L431xx, STM32L432xx and STM32L442xx; the
  sheet keeps its old link, which names only STM32L433xx/443xx.
- Table 3 has two columns, A and Z, and every row marks both, so every record
  lists both revisions and none has a fixed revision. Documentation errata in
  Table 4 have no record.
- `data/st/stm32l4/revisions-stm32l431-443.yaml` comes from Table 2: A is
  0x1000 and Z is 0x1001. No `device_id` is set.
- Most summaries are reused from ES0250 and other sheets whose text matches.
  New ones: 2.2.8 (port H pull registers also drive port I), 2.2.10 (no HSI48
  ready interrupt), 2.13.4 (TIM16 HSE/32 capture needs the RTC on HSE),
  2.15.8 (VBAT tamper on pins with an analog function), 2.15.9 (RTC_OUT on
  PB2 keeps PC13) and 2.19.3 (extra SPI clock at fPCLK/4 with a fast SYSCLK).

## Status for STM32L412xx/L422xB (ES0456)

- `data/st/stm32l4/errata-es0456.yaml` holds all 71 limitations of ES0456
  Rev 6 (2024-11-22), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Table 3 has one column, revision A, so every record
  lists A and none has a fixed revision. Documentation errata in Table 4 have
  no record. Rev 6 added the STM32L422xB part numbers to ES0456; the separate
  STM32L422xB sheet ES0457 (Rev 5, 2023-10-23) is older and is not used.
- `data/st/stm32l4/revisions-stm32l412-422.yaml` comes from Table 2: A is
  0x1000 for both lines. No `device_id` is set.
- Most summaries are reused from ES0318 and other sheets whose text matches;
  the I2C sections reuse the ES0318 records although ES0456 still says
  master/slave instead of controller/target. New ones: 2.2.5 (LSESYSDIS just
  before Stop 2), 2.2.6 (unbonded PB8/PB11 on 48-pin SMPS packages), 2.2.10
  (SRAM write error, 32-Kbyte instances), 2.6.9 (ADC_JSQR written during an
  injected conversion with JQDIS = 1), 2.6.12 (ADC inputs clamped to VDD, no
  VREFBUF), 2.12.1 (RTC_MISR/TAMP_MISR readable unprivileged), 2.12.2 (RTC
  writes lost when Stop/Standby is re-entered too soon), 2.12.3 (LPCAL
  calibration formula), 2.12.7 (wakeup timer also fires EXTI line 18) and
  2.16.3 (extra SPI clock, with the L412 SYSCLK limits).

## Status for STM32L451xx/L452xx/L462xx (ES0387)

- `data/st/stm32l4/errata-es0387.yaml` holds all 81 limitations of ES0387
  Rev 11 (2024-12-06), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Table 3 has one column, revision Y, so every record
  lists Y and none has a fixed revision. Documentation errata in Table 4 have
  no record.
- `data/st/stm32l4/revisions-stm32l451-462.yaml` comes from Table 2: Y is
  0x2001 for all three lines. No `device_id` is set.
- 77 summaries are reused from ES0318, whose text matches. New ones: 2.2.10
  (SRAM write error, 32-Kbyte instances in SRAM1 and SRAM2), 2.2.13 (BX from
  SRAM2 back to Flash can misexecute), 2.2.14 (OPTVERR set on first-lot
  parts; the sheet says date code 721 and later are fixed, which no revision
  field can express) and 2.19.3 (extra SPI clock; only SPI2 has a SYSCLK
  limit on these parts).

## Status for STM32L496xx/L4A6xx (ES0335)

- `data/st/stm32l4/errata-es0335.yaml` holds all 86 limitations of ES0335
  Rev 19 (2024-12-09), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Table 3 has one column, revision B, so every record
  lists B and none has a fixed revision. Documentation errata in Table 4 have
  no record.
- `data/st/stm32l4/revisions-stm32l496-4a6.yaml` comes from Table 2: B is
  0x2000. No `device_id` is set.
- Most summaries are reused from ES0318, ES0250 and other sheets whose text
  matches (FMC and OTG_FS from STM32F4 sheets). New ones: 2.2.8 (dual-bank
  boot with the BOOT0 pin), 2.2.9 (dual-bank boot and a stack pointer in the
  SRAM2 alias), 2.2.13 (SRAM write error with the L496 addresses), 2.10.2
  (COMP2 positive input above VDD), 2.11.1 (OPAMP1/2 inverting input above
  VDD/VDDA), 2.12.2 (TSC groups 2 and 8) and 2.22.3 (extra SPI clock, with
  the L496 SYSCLK limits).

## Status for STM32L4R5/R7/R9 and STM32L4S5/S7/S9 (ES0393)

- `data/st/stm32l4/errata-es0393.yaml` holds all 97 limitations of ES0393
  Rev 10 (2022-03-11), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). The same file is also served at the older dm00371862
  link. Table 3 has three columns, Y, W and V: 90 rows mark all three, five
  are fixed in W, one in V, and one (2.7.4, PSRAM burst byte writes) is
  present in V only. Documentation errata in Table 4 have no record.
- `data/st/stm32l4/revisions-stm32l4r-l4s.yaml` comes from Table 2: Y is
  0x1003, W is 0x100F and V is 0x101F. The part numbers are the Table 1
  references STM32L4Rxxx and STM32L4Sxxx. No `device_id` is set.
- Summaries are reused where the ST text matches ES0318, ES0456, ES0335 and
  STM32H7/G4/U5/F0 sheets (DMAMUX, DSI, FMC, two OCTOSPI rows, I2C/SPI
  rows). The USART and LPUART noisy-line rows (2.20.5, 2.21.1) share the
  STM32F0 summary (no workaround); the LPUART record gets its own id. 36 summaries are new: Flash/system 2.2.3, 2.2.4,
  2.2.6, 2.2.8 to 2.2.11, 2.2.13, PC13 with RTC_OUT on PB2 (2.3.1), firewall
  (2.4.1, 2.4.2), PSRAM (2.7.4), 21 OCTOSPI/OCTOSPIM rows (2.8.1 to 2.8.16,
  2.8.19 to 2.8.21, 2.8.23, 2.9.1), ADC channel 5 differential (2.10.8) and
  DSI (2.13.4, 2.13.5).
- 2.2.10 and 2.2.13 apply only to 1-Mbyte parts with early date codes; the
  records keep all part numbers and say so in the summary, as the table does.

## Status for STM32L4P5xx/L4Q5xx (ES0510)

- `data/st/stm32l4/errata-es0510.yaml` holds all 71 limitations of ES0510
  Rev 4 (2023-05-09), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Table 3 has one column, revision Z, so every record
  lists Z and none has a fixed revision. Documentation errata in Table 4 have
  no record.
- `data/st/stm32l4/revisions-stm32l4p5-q5.yaml` comes from Table 2: Z is
  0x1001. No `device_id` is set.
- Most summaries are reused from ES0393, ES0318 and the other L4 sheets
  above, and from STM32U5/H5/G0/G4 sheets whose text matches. The USART
  noisy-line row (2.17.2) has no workaround in the table. New ones: 2.2.9
  (PA4/PA5 stay analog while the DAC feeds OPAMP1/2), 2.6.1 (AND-match
  polling with every bit masked), 2.6.2 (odd address and length limits) and
  2.6.10 (partial read across a CSBOUND boundary).
## Status for STM32H723/H733/H725/H735/H730 (ES0491)

- `data/st/stm32h7/errata-es0491.yaml` holds all 98 limitations of ES0491
  Rev 9 (2024-06-17), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). Documentation errata in Table 4 (2.6.5, 2.8.14) have no
  record.
- Table 3 has two columns, A and Z. Sections 2.10.7, 2.10.8, 2.10.9 (ADC3)
  and 2.13.1 (OTFDEC keys and tamper) are marked for A only, so their records
  give Z as the fixed revision; 2.2.2 (OTFDEC keys and BKPRAMEN) is marked
  for Z only.
- `data/st/stm32h7/revisions-stm32h723.yaml` comes from Table 2: A is 0x1000
  and Z is 0x1001, for all five lines. No `device_id` is set.
- 78 summaries are reused from ES0392 and other sheets whose text matches
  (2.7.1 with FMC for FSMC, 2.18.5 with slave for target). 20 are new:
  2.2.2, 2.2.3, 2.2.5, 2.2.6, 2.5.1, 2.6.1, 2.8.1 to 2.8.5, 2.8.8, 2.8.9,
  2.10.7 to 2.10.11, 2.13.1 and 2.18.2 (the STM32F0 wording of the spurious
  bus error entry).

## Status for STM32H7A3/H7B3/H7B0 (ES0478)

- `data/st/stm32h7/errata-es0478.yaml` holds all 63 limitations of ES0478
  Rev 12 (2025-07-03), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). The documentation erratum in Table 4 (2.2.4) has no
  record.
- Table 3 has two columns, Z and X. Only 2.2.1 (system reset during a Flash
  operation) is marked for Z alone, so its record gives X as the fixed
  revision; every other record lists both.
- `data/st/stm32h7/revisions-stm32h7a3.yaml` comes from Table 2: Z is 0x1001
  and X is 0x1007, for STM32H7A3xI/G, STM32H7B0xB and STM32H7B3xI alike. No
  `device_id` is set.
- 54 summaries are reused from ES0491, ES0392 and other sheets whose text
  matches; 2.6.8 adds ES0478's note on unmasked bytes with DQS output on, and
  2.6.12 keeps only the three workaround options ES0478 gives. 9 are new:
  2.1.1, 2.2.1, 2.6.1, 2.6.2, 2.6.3, 2.6.14, 2.10.1, and 2.14.2 and 2.14.3
  (the STM32F0 wording of those I2C entries).

## Status for STM32H7R3/H7R7/H7S3/H7S7 (ES0596)

- `data/st/stm32h7/errata-es0596.yaml` holds 98 records for the 98
  limitations of ES0596 Rev 10 (2026-05-21), read from the PDF itself
  (SHA-256 in `sources/st.yaml`). Documentation errata in Table 4 (2.3.4,
  2.4.12) have no record.
- Table 3 has two columns, Y and B. Sections 2.2.5, 2.2.7, 2.2.8, 2.2.9,
  2.10.1 and 2.16.2 are marked for Y only (fixed in B); 2.16.1 (noisy
  receive line) is marked for B only. Sections 2.2.10 to 2.2.14 print
  "A/-", "P/-" or "N/-" for B: their records list B in
  `partially_affected_revisions`, since ST says only parts with system flash
  security package (SFSP) earlier than 2.1.0 are affected.
- Table 3 numbers the OTG_HS row "False OTG_GINTSTS.CIDSCHG interrupt after
  reset" 2.20.3, which is the number of the OTG_FS section of the same title;
  the OTG_HS section is 2.21.2. The 2.21.2 record takes that row's revisions
  and marks `affected_silicon_revisions` unverified, so the cross-check
  reports it as a note. This adds one record and one field to the ST budget in
  `tests/query/test_unverified_budget.py`.
- `data/st/stm32h7/revisions-stm32h7rs.yaml` comes from Table 2: Y is 0x1003
  and B is 0x2000. No `device_id` is set.
- 77 summaries are reused from ES0392, ES0499, ES0553, ES0561, ES0621, ES0639
  and other sheets whose text matches; OCTOSPI and HSPI names in reused XSPI
  summaries become XSPI, and 2.2.4 adds the LSCO-on-PA2 example. 21 are new:
  2.2.1 to 2.2.3, 2.2.5, 2.2.7 to 2.2.19, 2.4.7, 2.4.11, 2.5.1 and 2.10.1.

## Status for STM32H7P4/H7P5 (ES0678)

- `data/st/stm32h7/errata-es0678.yaml` holds all 35 limitations of ES0678
  Rev 1 (2026-10-23), read from the PDF itself (SHA-256 in
  `sources/st.yaml`). The documentation erratum in Table 4 (2.3.5) has no
  record. Table 3 has one column, Z, so every record lists Z and none has a
  fixed revision.
- `data/st/stm32h7/revisions-stm32h7p.yaml` comes from Table 2: Z is 0x1001.
  Table 2 names no register for REV_ID, so the map marks `id_source`
  unverified. This adds one map to the ST revision-map budget in
  `tests/query/test_unverified_budget.py`. No `device_id` is set.
- 26 summaries are reused from ES0392, ES0499, ES0250 and other sheets whose
  text matches. 9 are new: 2.2.1 (NJTRST low resets SWD), 2.4.1 to 2.4.3
  (XSPI), 2.6.1 and 2.6.2 (dual-mode ADC timing), 2.7.2 to 2.7.4 (HRTIM
  deadtime).

## Status for STM32F412 (ES0305) and STM32F413/F423 (ES0372)

- `errata-es0305.yaml` holds all 72 limitations of ES0305 Rev 15
  (2025-02-14), Table 3 columns Z, B, 1, C, and `errata-es0372.yaml` all 71
  of ES0372 Rev 8 (2026-04-08), columns A, 1. Both are read from the PDF
  itself (SHA-256 in `sources/st.yaml`); the cross-check confirms every
  Table 3 row. Documentation errata in Table 4 have no record.
- Revision maps from Table 2: `revisions-stm32f412.yaml` (Z 0x1001, B
  0x2000, 1 and C both 0x3000) and `revisions-stm32f413-423.yaml` (A and 1
  both 0x1000). Revisions that share a REV_ID are merged cells in Table 2;
  the package marking tells them apart. No `device_id` is set.
- Only ES0305 2.2.13 (Flash sector erase on sectors 5 to 11) differs between
  columns: revision Z only, fixed in B.
- ES0372 describes a section 2.2.13 (overconsumption entering Shutdown with
  the SMPS) that neither Table 3 nor Table 4 lists; it has no record.
- Most summaries are reused from sheets whose text matches. New ones: ES0305
  2.2.13 and ES0372 2.14.6 (SPI CRC frozen in DMA full-duplex mode). The
  FSMC records name the controller as each sheet does.

## Status for STM32F469/F479 (ES0321) and STM32F410 (ES0325)

- `errata-es0321.yaml` holds all 90 limitations of ES0321 Rev 14
  (2026-07-17), Table 3 columns A, 1, and `errata-es0325.yaml` all 58 of
  ES0325 Rev 7 (2025-02-14), columns A, 1, Z. Both are read from the PDF
  itself (SHA-256 in `sources/st.yaml`); the cross-check confirms every
  Table 3 row. Documentation errata in Table 4 have no record.
- Revision maps from Table 2: `revisions-stm32f469-479.yaml` and
  `revisions-stm32f410.yaml` (A and 1 both 0x1000, merged cells in Table 2;
  the package marking tells them apart). ES0325 Table 3 has a column Z that
  Table 2 does not list; the F410 map keeps Z with no REV_ID and marks
  `revisions` unverified, which adds one map to the ST revision-map budget in
  `tests/query/test_unverified_budget.py`. No `device_id` is set.
- Most summaries are reused from sheets whose text matches. New ones: ES0321
  2.14.7 (SPI CRC frozen in DMA full-duplex mode), 2.2.13 (WUPF stuck after
  an RTC wakeup from Standby) and 2.2.14 (FMC_SDNWEN not on PA7). The FMC
  records name the controller as the sheet does, and ES0321 2.2.10 adds that
  sheet's package list.
- `tests/query/test_real_data.py` used STM32F469NI as an STM32F4 part with no
  data; it now uses STM32F439ZI.

## Status for STM32F071 (ES0234) and STM32F072 (ES0223)

- `data/st/stm32f0/errata-es0234.yaml` holds all 53 limitations of ES0234
  Rev 5 (2020-11-27) and `data/st/stm32f0/errata-es0223.yaml` all 59 of
  ES0223 Rev 6 (2020-10-12), read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). Affected revisions and workaround status follow
  Table 3; the cross-check confirms every row.
- Revision maps come from Table 2: Z (0x1001), B (0x2000), Y/1/2 (0x2001) in
  `revisions-stm32f071.yaml` and Z, B, Y/1 in `revisions-stm32f072.yaml`.
- Documentation errata in Table 4 have no record. ES0223 section 2.8.2
  (TRGO and TRGO2 trigger output failure) is in neither Table 3 nor Table 4;
  ES0234 lists the same text as a documentation erratum, so it has no record
  either.
- Limitations that read the same as in an existing sheet reuse its summary
  after a text comparison; the others share the summaries written for the
  STM32F0 sheets.

## Status for STM32F038 (ES0265), STM32F048 (ES0264) and STM32F058 (ES0263)

- `data/st/stm32f0/errata-es0265.yaml` holds all 50 limitations of ES0265
  Rev 5 (2020-10-07), `errata-es0264.yaml` all 45 of ES0264 Rev 4
  (2020-10-15) and `errata-es0263.yaml` all 54 of ES0263 Rev 4 (2020-10-15), read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). The cross-check confirms every summary-table row.
- ES0265 numbers its tables like the newer sheets (Table 1 parts, Table 2
  variants, Table 3 limitations). ES0264 and ES0263 have no table of part
  numbers: Table 1 is the variants, Table 2 the limitations and Table 3 the
  documentation errata; their records name the parts in the sheet titles
  (STM32F048C6/G6/T6, STM32F058C8/R8). Each summary table has one column (A/1,
  A, B/1/2), so no record has a fixed revision.
- Revision maps: `revisions-stm32f038.yaml` (A/1 = 0x1000),
  `revisions-stm32f048.yaml` (A = 0x1000) and `revisions-stm32f058.yaml`
  (B/1/2 = 0x2000). No `device_id` is set.
- These are the 1.8 V parts of STM32F031, STM32F042 and STM32F051, and most
  sections read the same as in ES0236, ES0243 or ES0202, so their summaries
  are reused after a text comparison. ES0265 2.3.1 (PB0 and PB1 on 20-, 25-
  and 28-pin packages) is new.
- ES0265 2.2.2 (WLCSP25 date code) is a Table 3 row and is described in
  section 2, although the Rev 5 history also lists it as removed; it keeps
  its record.
- ES0263 section 2.2.1 (Standby wake-up with several wake-up sources) is
  described in section 2 but is in neither Table 2 nor Table 3, so it has no
  record, as with ES0223 2.8.2.
- Documentation errata have no record.

## Status for STM32F078 (ES0262) and STM32F098 (ES0283)

- `data/st/stm32f0/errata-es0262.yaml` holds all 53 limitations of ES0262
  Rev 4 (2020-10-12) and `data/st/stm32f0/errata-es0283.yaml` all 43 of
  ES0283 Rev 4 (2020-10-09), read from the PDFs themselves (SHA-256 in
  `sources/st.yaml`). In these sheets Table 1 lists the device variants,
  Table 2 the limitations and Table 3 the documentation errata. Table 2 has
  one column (Y/1 in ES0262, A in ES0283), so no record has a fixed
  revision; the cross-check confirms every row.
- Revision maps come from Table 1: Y and 1 (both 0x2001) in
  `revisions-stm32f078.yaml` and A (0x1000) in `revisions-stm32f098.yaml`.
  The part numbers are the ones Table 1 names (CB/RB/VB, CC/RC/VC).
- Documentation errata in Table 3 have no record.
- These are the 1.8 V siblings of STM32F072 (ES0223) and STM32F091 (ES0282).
  Sections that read the same as the sibling reuse its summary after a text
  comparison. ES0262 2.7.1 (VREFINT scaler startup) also states that VDDA
  must be at least 2 V, so it has its own summary; ES0262 2.14.3 has no SPI2
  remap alternative, so it reuses the ES0243 summary. ES0283 2.4.1 adds the
  HAL sentence that ES0223 also has, so it reuses the ES0223 summary.

## Status for STM32G491xx/4A1xx (ES0523)

- `data/st/stm32g4/errata-es0523.yaml` holds the 57 limitations of ES0523
  Rev 7 (2 November 2026), read on 2026-12-14 from the PDF itself (SHA-256
  in `sources/st.yaml`). The sheet has no documentation errata.
- Table 3 has columns Rev. A and Rev. Z; only 2.6.8 (ADC channel 0) is fixed
  in Z. `data/st/stm32g4/revisions-stm32g491.yaml` comes from Table 2: A is
  0x1000, Z is 0x1001.
- Every section prints the same text as a section of ES0430 (STM32G474) and
  reuses its summary after a text comparison, with three adjustments: 2.6.8
  names revision A instead of ES0430's Y, 2.6.9 lists only the ADC1/ADC2 and
  all-ADC concurrent set-ups, and 2.7.1 names the VINM0 pins of OPAMP1, 2, 3
  and 6 only.

## Status for STM32C031x4/x6 (ES0568)

- `data/st/stm32c0/errata-es0568.yaml` holds the 31 limitations of ES0568
  Rev 4 (22 June 2023), read on 2026-12-14 from the PDF itself (SHA-256 in
  `sources/st.yaml`). The sheet has no documentation errata.
- Table 3 has columns Rev. A and Rev. Z; the System rows 2.2.1 to 2.2.7 are
  absent in Z. `data/st/stm32c0/revisions-stm32c031.yaml` comes from Table 2:
  A is 0x1000, Z is 0x1001.
- 27 sections print the same text and status as ES0569 (STM32C011), 2.4.1 as
  ES0624 (ES0569 prints DMAMUX_CCFR there) and 2.2.8 as ES0412 (STM32G081);
  those summaries are reused. 2.2.6 (PC14 HSE bypass on 48-pin packages) and
  2.2.7 (PB0/1/2/10 negative injection) are new.

## Status for STM32F101xF/G and STM32F103xF/G XL-density (ES0346)

- `data/st/stm32f1/errata-es0346.yaml` holds all 67 limitations of ES0346
  Rev 7 (2022-07-22), Table 3, read from the PDF itself (SHA-256 in
  `sources/st.yaml`) on 2026-12-14. Table 3 has columns Rev. 1 and Rev. A
  with the same status on every row, so no record has a fixed-in revision.
- Every section except 2.1.7 prints the same text as a section of ES0340
  (STM32F101xC/D/E, STM32F103xC/D/E); those summaries are reused after a word
  comparison (only page headers differ). 2.1.7 (Arm 463769, an unaligned
  store across an MPU region border) is new. The two ES0340 workarounds that
  are marked unverified there (2.3.13, 2.9.4) read clearly in ES0346 2.3.9
  and 2.9.4, so the ES0346 records carry no unverified mark.
- As in ES0340, sections 2.8.3 and 2.8.4 repeat 2.8.1 and 2.8.2 word for word
  and are not in Table 3; the Table 4 documentation errata 2.4.2 and 2.7.2
  have no record.
- `data/st/stm32f1/revisions-stm32f103xl.yaml` comes from Table 2: one row for
  both lines, markings 1 and A, REV_ID 0x1000 for both, so the value alone is
  refused as ambiguous. Its part numbers (xF, xG) do not overlap the other
  STM32F1 maps.

## Status for STM32F205/207 and STM32F215/217 (ES0005)

- `data/st/stm32f2/errata-es0005.yaml` (new family directory `stm32f2`)
  holds the 67 limitations of ES0005 Rev 12 (2026-07-22) plus section 2.7.1,
  read from the PDF itself (SHA-256 in `sources/st.yaml`) on 2026-12-14.
- The sheet uses the older "Table 4. Summary of silicon limitations" layout
  with one column for revisions Y, X, 1, V, 2, 3, 4 and 5, and marks 2.3.1
  (PC13 as RTC_ALARM open-drain output) with D, documentation erratum.
  `st_table._old_limitations` now leaves such D rows out, so 2.3.1 has no
  record. 2.6.5 is called a documentation error in its text but carries A in
  the table, so it has a record.
- Section 2.7.1 (idle frame not detected with a faster transmitter) is
  described in section 2 but missing from Table 4, so its
  `affected_silicon_revisions` are marked unverified. 2.13.2 is N in the
  table although its text gives a workaround; the status follows the table.
- 50 sections read the same as sections of ES0182 (STM32F405/407), ES0340 or
  ES0412 and reuse those summaries after reading both; 2.1.5, 2.1.11 and
  2.11.3 reuse one with a small change to match ES0005 (NJTRST also lost to
  other alternate functions; no dummy-read option; avoid the flush command).
  15 summaries are new. The Cortex-M3 core items of section 1 are not in
  Table 4 and have no record.
- `data/st/stm32f2/revisions-stm32f205-217.yaml` lists the revisions of
  Table 1 in its order. The sheet prints no REV_ID; RM0033 Rev 10 section
  32.6.1 gives them for DEV_ID 0x411 (Y 0x2001, X 0x2003, 1 0x2007, V 0x200F,
  2 and 3 0x201F, 4 and 5 0x203F), kept in `id_value_source` (P22, A-025).
  Revisions 2/3 and 4/5 share a REV_ID; the package marking tells them apart.

## Status for STM32MP151x/153x/157x (ES0438) and STM32MP131x/133x/135x (ES0539)

> Parked: the STM32MP1 and STM32MP2 records left `main` on 2026-12-15 (out of the
> 1.0 scope) and are kept on branch `parked/stm32mp`. The notes below describe that branch.

- New family `stm32mp1` (Cortex-A7 microprocessors with a Cortex-M4 on
  STM32MP15), added on the maintainer's request. Both sheets were read from
  the PDFs themselves (SHA-256 in `sources/st.yaml`) on 2026-12-14.
- `data/st/stm32mp1/errata-es0438.yaml` holds all 119 limitations of ES0438
  Rev 13 (2025-10-28), Table 3 (columns Rev. B, Z, Y). The row of 2.2.2 starts
  with the function name "Arm Cortex-M4", which the table reader did not
  accept because of the hyphen; `_ROW_RE` now allows a hyphen in the function
  name. The same change makes the reader find the 2.1.2 rows of ES0556 and
  ES0557 (also "Arm Cortex-M4"), whose records mark their revisions
  unverified for that reason.
- `data/st/stm32mp1/errata-es0539.yaml` holds all 74 limitations of ES0539
  Rev 6 (2025-07-04), Table 3 (columns Rev. Z, Y, the same status on every
  row).
- Arm core errata carry `vendor_ref` with the Arm ID the sheets print
  (Cortex-A7: 844169, 814220, 809719, 805420, 804069; Cortex-M4 on STM32MP15:
  752770, 776924, 838869). Sections that read the same as a section already
  in the repository (word comparison, apart from part names and figure or
  table numbers) reuse its summary: 65 in ES0438, 69 in ES0539 (most from
  ES0438 itself). The rest are new.
- Part numbers are the references of Table 1 (STM32MP151x, STM32MP153x,
  STM32MP157x; STM32MP131x, STM32MP133x, STM32MP135x); the two maps do not
  overlap.
- `revisions-stm32mp15.yaml`: B 0x2000, Z 0x2001, Y 0x2003 from ES0438
  Table 2 (note 2 calls DBGMCU_IDC a fuse; location and field kept as
  printed). `revisions-stm32mp13.yaml`: Table 2 lists only Y (0x1003); Z is a
  Table 3 column with no REV_ID, so `revisions` is marked unverified.
- A peripheral key `ddr` (synonym `ddrphyc`) is added to
  `schema/peripherals.yaml` for the DDRPHYC errata of ES0438.
## Status for STM32MP23xx/25xx (ES0598) and STM32MP21xA/C/D/F (ES0628)

> Parked on branch `parked/stm32mp` since 2026-12-15, like STM32MP1 above.

- New family directory `data/st/stm32mp2` (microprocessors: Cortex-A35 with
  Cortex-M33), in scope on the maintainer's request. Part numbers are the
  Table 1 reference patterns (`STM32MP231x` ... `STM32MP257x`,
  `STM32MP211x` ... `STM32MP215x`).
- `data/st/stm32mp2/errata-es0598.yaml` holds the 99 limitations of ES0598
  Rev 6 (27 May 2026) and `errata-es0628.yaml` the 58 limitations of ES0628
  Rev 1 (22 August 2025), read on 2026-12-14 from the PDFs themselves
  (SHA-256 in `sources/st.yaml`). Table 4 documentation errata have no record
  (ES0598: 2.3.10, 2.3.32, 2.3.35 to 2.3.37, 2.5.8, 2.5.13, 2.23.5; ES0628:
  2.6.7).
- ES0598 Table 3 columns are revisions B, Y and X. Table 2 gives revision B
  to STM32MP25xx only, so `revisions-stm32mp25.yaml` has B, Y, X and
  `revisions-stm32mp23.yaml` has Y, X; the five rows marked for B alone
  (2.3.7, 2.3.8, 2.3.11, 2.3.12, 2.10.2) name the STM32MP25 parts only. ST
  prints the 6-bit REV_ID (BSEC_FVR102 fuse word) in binary (B 0b000000,
  Y 0b010001, X 0b010010); the maps give the same values in hex because the
  schema takes no binary literal. ES0628 Table 3 columns are A and Z;
  `revisions-stm32mp21.yaml` gives REV_ID 0x1000 and 0x1001 (DBGMCU_IDCODE).
- The six Cortex-A35 sections (2.1.x of both sheets) carry the Arm erratum
  number as `vendor_ref`. ES0598 has 52 new summaries; the rest are reused
  after a text comparison, 2.6.1 from the STM32H7R/S XSPI text with OCTOSPI
  names. ES0628 has 5 new summaries (2.3.2, 2.3.12, 2.3.13, 2.3.14, 2.4.1);
  the rest reuse ES0598 or earlier sheets, 2.6.12 from the STM32N6 XSPI text
  with OCTOSPI names.
- `st_table.py` now accepts a hyphen in the Table 3 function column
  ("Arm Cortex-M33"), which these sheets print on the same line as a row.

## Status for STM32F301x6/x8 (ES0237), STM32F302xD/xE (ES0284) and STM32F398VE (ES0297)

- Read on 2026-12-14 from the PDFs themselves (SHA-256 in `sources/st.yaml`).
- `data/st/stm32f3/errata-es0237.yaml` holds the 39 limitations of ES0237
  Rev 8 (28 February 2019), Table 3, one column (Rev. Z). Every section reads
  word for word as the same-numbered section of ES0247 (STM32F302x6/x8), so
  all 39 summaries reuse the ES0247 records. Table 4 documentation errata
  (2.7.1, 2.10.6, 2.11.4, 2.12.5) have no record.
  `revisions-stm32f301.yaml` comes from Table 2: Z 0x1001.
- `data/st/stm32f3/errata-es0284.yaml` holds the 27 limitations of ES0284
  Rev 5 (17 December 2018) and `errata-es0297.yaml` the 29 limitations of
  ES0297 Rev 5 (17 December 2018), both in the older "Summary of silicon
  limitations" layout with one column (Rev. Y). ES0297 has the sections of
  ES0261 (STM32F303xD/xE) with the same numbers; ES0284 lacks ES0261 2.1.4
  and 2.8.1, so its USART and FMC sections are numbered one lower. All
  summaries reuse the ES0261 records after a word comparison; ES0297 2.10.3
  leaves out "multiplexed or not", which ES0297 does not print. As in
  ES0261, section 2.3 (no comparator window mode) has no table row, so its
  revisions are unverified (one record in each sheet), and ES0297 2.8.1
  carries `no-steps-in-source`. Table 2/3 Cortex-M4 items have no record.
- Two reused summaries per file (ES0237 2.10.7 and 2.10.8; ES0284 2.6.6 and
  2.8.4; ES0297 2.6.6 and 2.9.4) are reworded, as the earlier text repeated
  ST's phrasing; the ES0247 and ES0261 records are unchanged.
- `revisions-stm32f302de.yaml` and `revisions-stm32f398.yaml` list revision
  Y; the sheets print no REV_ID value. For F398 RM0316 Rev 10 section 33.6.1
  gives REV_ID 0x1003 for revision Y of DEV_ID 0x446 (P22, A-025). RM0365
  (F302xD/E) gives only an example REV_ID, so the F302DE map stays
  unverified.
- Unverified budget needed: ST records +2 (31, 33 to 33, 35), ST revision
  maps +2 (24 to 26).

## Status for STM32F74xxx/STM32F75xxx (ES0290) and STM32F72xxx/STM32F73xxx (ES0360)

- `data/st/stm32f7/errata-es0290.yaml` holds the 36 limitations of ES0290
  Rev 7 (18 July 2019) and `errata-es0360.yaml` the 26 limitations of ES0360
  Rev 5 (5 February 2020), read on 2026-12-14 from the PDFs themselves
  (SHA-256 in `sources/st.yaml`). Neither sheet has a table of documentation
  errata; the Arm Cortex-M7 errata listed in their Table 4 have no sections
  and no record.
- The ES0290 records start from agent B's draft (PR #211), checked against
  the PDF: part numbers now include STM32F756xx and STM32F750x8 (Table 1;
  Table 2 gives both references the same row), the summaries of 2.2.1,
  2.3.3 and 2.4.1 and a trigger of 2.14.2 were corrected, and 2.4.4, 2.9.1
  and 2.13.1 were reworded away from the ST text. Thirteen summaries are
  reused from earlier sheets after a text comparison. ES0360 reuses the
  ES0290 summary for every section whose text is word for word the same
  (all but 2.2.4, PCROP, which is new).
- Table 3 of both sheets has one status column for two marking codes:
  Z and 1 (REV_ID 0x1001) in `revisions-stm32f74x-75x.yaml`, A and 1
  (REV_ID 0x1000) in `revisions-stm32f72x-73x.yaml`.
- `st_table.py`: these sheets head section 2 "Description of device
  limitations" and have no Table 4 of documentation errata, so the table
  reader now also stops at that heading (before, the body headings
  overwrote every row with no cells); the function column may hold "®"
  ("Cortex®-M7" on the 2.1.1 row).
