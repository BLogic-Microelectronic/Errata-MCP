# Texas Instruments data

`data/ti/mspm0g/` is written from TI's errata PDF through a generator script
that is kept outside the repository. The PDF was read through a web text
extractor; no importer script ships yet.

`ti_freshness.py` checks that `data/ti/` still matches the documents it cites:
it reads each PDF from the cited `source.url` (needs `pdftotext`,
poppler-utils) and reports a newer revision letter after the literature number
(`SLAZ742H`) and advisory ids (`ADC_ERR_01`) added or removed. It writes
nothing. The `ti-freshness.yml` workflow runs it every Monday and on demand,
not on pull requests. Offline: `python importers/ti/ti_freshness.py --only
SLAZ742 --text SLAZ742=slaz742.txt` with the `pdftotext -layout` output.
Ids that a document's errata notes say do not affect the device ("UART_ERR_02
does not affect this device") are not reported as missing records. Ids a
document only mentions in passing are listed by hand in `MENTIONED_ONLY`, per
document revision, so a new revision is checked again.

`ti_table.py` reads a document's advisory tables (functional, debug-only and
the others, up to "Advisory Descriptions"): each advisory row and the
revisions its check marks fall under, with column headings that span two lines
("Rev A (Prototype X-" over "Marked Products)") or name several revisions
("Rev B, C, D"). MSP430 sheets print one "Rev X" per line above "Errata
Number" and use ids without `_ERR_` (`BCL12`, `USCI40`); both are read, and
`ti_freshness.py` takes those ids from the tables. Tiva C (TM4C) sheets have
one "Advisory to Silicon Revision Matrix" over several pages instead, with
numbered revisions and an X under each affected one; it is read the same way. C2000
sheets (SPRZ412) have an "Advisories Matrix" with a "Yes" (or a dash) under
each revision and no advisory ids at all; the rows are keyed by their title,
and `titles/<DOCUMENT_ID>.yaml` maps each record id to its title, for both the
table check and `ti_freshness.py`. An advisory listed in two tables keeps the first table's
marks and the other is printed as a note. ARM's Cortex-M4F errata notice
(SPMZ637, see below) has no table: each erratum's "Fault status: ..., Present
in: r0p0,r0p1" line gives its core revisions, and its rows are keyed
`Arm 752770`. `importers/source_tables.py` uses it
on every pull request to compare each record's affected revisions with its
row.

`workaround.steps` for every TI record with a workaround were written on
2026-12-13 from each record's own document (the revisions in the tables
below), in our own words.

## MSPM0G3x0x, MSPM0G1x0x (SLAZ742)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ742, MSPM0G3x0x, MSPM0G1x0x, MSPM0G3x0x-Q1 Microcontrollers Errata | H (2026-08-31) | 87 |

- One record per advisory. `vendor_ref` and `source.section` are the advisory
  id (`ADC_ERR_01`); record ids are `ti-mspm0g-<peripheral>-<advisory>`.
- Silicon revisions B, C and D read 1, 2 and 3 in `DEVICEID.VERSION`
  (section 5.1, Table 5-1). The revision map uses raw values.
- Affected revisions come from Table 1-1. Two records keep them in
  `unverified_fields`: SYSPLL_ERR_01 (two marks whose columns the text extract
  does not show; recorded as B and C) and PMCU_ERR_06 (described in the
  advisory section but missing from the table; recorded as B, C and D).
- GPIO_ERR_03 affects only debugging and is listed for B and C.
- The -Q1 automotive parts share the part-number prefix, so the patterns
  `MSPM0G3x0x` and `MSPM0G1x0x` match them too.
- Peripheral names: CPU cache and prefetch errata use `cache`, BSL and SYSCTL
  use `system` (clock-related SYSCTL errata use `clock`), CLK, SYSOSC, SYSPLL
  and FCC use `clock`, IOMUX uses `gpio`, PMCU and PWREN use `power`, UART
  uses `usart`, VREF uses `vrefbuf` and WWDT uses `watchdog`. MATHACL got its
  own key, `mathacl`.

## MSPM0L110x, MSPM0L13xx (SLAZ741)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ741, MSPM0L110x, MSPM0L13xx Microcontrollers Errata | E (2026-07-30) | 80 |

- Same record layout as SLAZ742: ids `ti-mspm0l-<peripheral>-<advisory>`,
  `vendor_ref` and `source.section` the advisory id.
- Each summary was written from SLAZ741E's own text. Many advisories share ids
  and wording with SLAZ742; where the text differs (ADC_ERR_05, GPIO_ERR_06,
  SYSOSC_ERR_04, I2C_ERR_04) the record follows SLAZ741E.
- Revisions C and D both read 1 (section 6.1, Table 6-1); the revision map
  says so and resolving the value 1 alone returns no revision. SLAZ741E does
  not name the register, so `id_source` (DEVICEID.VERSION, the name SLAZ742
  uses) is unverified.
- ADC_ERR_04 and FLASH_ERR_04 have one mark in the table whose column the text
  extract does not show; the sheet says they no longer affect the device. They
  are recorded for C, fixed in D, with revisions unverified.
- PMCU_ERR_01 and PMCU_ERR_02 are listed under the GPIO module (PA2/ROSC pin)
  and use `gpio`; PMCU_ERR_03, PMCU_ERR_13 and SYSCTL_ERR_11 (brown-out and
  wake-up) use `power`.

## MSPM0C1103, MSPM0C1104, MSPS003F3, MSPS003F4 (SLAZ753)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ753, MSPM0C1103, MSPM0C1104, MSPM0C1103-Q1, MSPM0C1104-Q1, MSPS003F3, MSPS003F4 Microcontrollers Errata | D (2026-07-30) | 55 |

- Part patterns `MSPM0C110x` and `MSPS003Fx`; the -Q1 parts match by prefix.
- The functional table has a single "Rev B, C, D" column that marks every
  advisory. Revisions B, C and D read 0x1, 0x2 and 0x3 (section 5.1,
  Table 5-1); as on MSPM0L, `id_source` is unverified.
- Fifty-one advisories have the same text as in SLAZ741E and reuse those
  summaries after both were read. ADC_ERR_09 (offset calibration), CLK_ERR_02,
  GPIO_ERR_09 and SYSCTL_ERR_07 are new.
- GPIO_ERR_03 is also in the debug-only table under "Rev A, C, D", though the
  sheet knows no revision A, so its revisions are unverified.

## MSPM0G351x, MSPM0G151x, MSPM0G3529 (SLAZ758)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ758, MSPM0G351x, MSPM0G151x, MSPM0G351x-Q1, MSPM0G3529-Q1 Microcontrollers Errata | E (2026-07-28) | 71 |

- Part patterns `MSPM0G351x`, `MSPM0G151x` and `MSPM0G3529`; the -Q1 parts
  match by prefix. These do not overlap the SLAZ742 patterns `MSPM0G3x0x` and
  `MSPM0G1x0x`, so MSPM0G3507 stays with SLAZ742.
- Table 1-1 has columns Rev A, Rev C and Rev D. Revisions A (prototype parts
  marked X) and C both read 0 and D reads 1 (section 5.1, Table 5-1); as on
  MSPM0L, `id_source` is unverified.
- In the PDF's Table 1-1, ADC_ERR_10 and SYSPLL_ERR_01 are marked for A and C
  (fixed in D), PMCU_ERR_10 for A only (fixed in C) and RTC_ERR_01 for C and
  D. The text extract did not show these columns; they were read from the PDF
  by `importers/source_tables.py`. SRAM_ERR_03 is Rev A only, as its text
  says. UART_ERR_02 is listed without marks and the sheet says it does not
  affect this device, so it has no record. GPIO_ERR_03 comes from the
  debug-only table (Rev A, C, D).
- Fifty-six advisories reuse SLAZ742H summaries and FLASH_ERR_03 reuses
  SLAZ741E, after both texts were read; RST_ERR_02 and SYSPLL_ERR_01 have
  their workarounds rewritten from SLAZ758. Fourteen are new: ADC_ERR_10,
  AES_ERR_01/02, DMA_ERR_02, FLASH_ERR_01/09, GPIO_ERR_08, KEYSTORE_ERR_01,
  PMCU_ERR_09/11/12, SRAM_ERR_03, SYSCTL_ERR_01 and SYSOSC_ERR_07.
- AES and KEYSTORE records use `crypto`; `aes` is now a synonym of `crypto` in
  `schema/peripherals.yaml`.

## MSPM0H3215, MSPM0H3216 (SLAZ763)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ763, MSPM0H3215, MSPM0H3216 Microcontrollers Errata | B (2026-02-28) | 41 |

- Part patterns `MSPM0H3215` and `MSPM0H3216`. The sheet does not name the
  -Q1 parts and TI's MSPM0H3216-Q1 page lists no errata, so the revision map
  excludes `MSPM0H3215-Q1` and `MSPM0H3216-Q1`.
- The functional table has a single "Rev A" column that marks all 41
  advisories; there are no debug-only advisories. Revision A reads 1
  (section 5.1, Table 5-1); `id_source` is unverified as on MSPM0L.
- Thirty-four summaries reuse SLAZ742H and two (GPIO_ERR_08, SYSCTL_ERR_01)
  reuse SLAZ758E after both texts were read. RST_ERR_01 has the same number as
  on MSPM0G but a different issue (NRST pulses under 608 us after LFCLK_IN is
  disabled), so it has its own summary. LFXT_ERR_03, LFXT_ERR_04, PMCU_ERR_13
  and SWD_ERR_01 are new; LFXT_ERR_03 (PA26/PA27 lost as I/O) uses `gpio`.

## MSPM0L222x, MSPM0L122x (SLAZ755)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ755, MSPM0L222x, MSPM0L122x, MSPM0L222x-Q1, MSPM0L122x-Q1 Microcontrollers Errata | D (2026-07-30) | 75 |

- Part patterns `MSPM0L222x` and `MSPM0L122x`; the -Q1 parts match by prefix.
  They do not overlap the SLAZ741 patterns `MSPM0L110x` and `MSPM0L13xx`.
- The functional table has columns Rev A and Rev B; revision A reads 0x0 and
  B reads 0x1 (section 5.1, Table 5-1). `id_source` is unverified as on MSPM0L.
- ADC_ERR_06, LCD_ERR_01, LFSS_ERR_01 and LFSS_ERR_02 are marked for Rev A
  only in the PDF's table, so they are recorded for A, fixed in B. The text
  extract did not show the column; it was read from the PDF by
  `importers/source_tables.py`. I2C_ERR_01 is
  listed without marks and the sheet says it does not affect this device, so
  it has no record.
- Summaries were reused where the texts match: 49 from SLAZ741E, 8 from
  SLAZ742H (RST_ERR_02 with the SLAZ758 workaround, SYSCTL_ERR_04 without a
  workaround, as SLAZ755 gives none), 5 from SLAZ758E and RST_ERR_01 from
  SLAZ763B. PMCU_ERR_09 differs from the SLAZ758 advisory of the same number
  (NRST held over 1 s) and has its own summary. Twelve advisories are new,
  among them LCD, LFSS, LFXT, RTC_A and TAMPERIO ones.

## MSPM0L111x (SLAZ759)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ759, MSPM0L111x Microcontrollers Errata | B (2026-07-31) | 59 |

- Part pattern `MSPM0L111x`; it does not overlap the SLAZ741 pattern
  `MSPM0L110x`.
- The functional table has a single "Rev A, B" column that marks all 59
  advisories. Revisions A and B both read 0x0 (section 5, Die Revisions), so
  the value alone is refused as ambiguous; `id_source` is unverified.
- FLASH_ERR_09 names MSPM0L1116 (not MSPM0L1117) as affected, so that record
  lists `MSPM0L1116` only.
- GPIO_ERR_06 and SPI_ERR_05 share numbers with other MSPM0 sheets but give
  different workarounds here, and SYSOSC_ERR_04 gives none, so they have their
  own summaries. GPIO_ERR_05, PMCU_ERR_14 (GPIO-triggered DMA, under `dma`) and
  SYSCTL_ERR_10 are new. The rest reuse SLAZ742H (44), SLAZ741E (2), SLAZ753D
  (CLK_ERR_02) and SLAZ758E (5) summaries after both texts were read.

## MSPM0L112x and MSPM0L211x (SLAZ766)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ766, MSPM0L112x and MSPM0L211x Microcontroller Errata | A (2026-08-18) | 43 |

- Part patterns `MSPM0L112x` and `MSPM0L211x`; they do not overlap the
  SLAZ759 (`MSPM0L111x`) or SLAZ755 (`MSPM0L222x`) patterns.
- Every page and TI's document viewer show the literature number SLAZ766A,
  but the revision history line reads "Changes from November 1, 2025 to
  August 18, 2026 (from Revision A (Nov 2025) to Revision B (Aug 2026))". The
  newer TI sheets count the first issue as revision A in that line, so we
  cite the literature number and take the date from the end of the range.
- The functional table has one "Rev A" column marking all 43 advisories;
  revision A reads 0 (section 5.1, Table 5-1). `id_source` is unverified.
- UNICOMMUART_ERR_08 and UNICOMMUART_ERR_11 are described in section 6 but
  are not in the advisory table, so they have no record.
- The UNICOMM I2C, SPI and UART advisories (16), COMP_ERR_06, SYSCTL_ERR_11
  and SYSCTL_ERR_12 are new. The rest reuse SLAZ742H (16, SYSCTL_ERR_04
  without a workaround as in SLAZ755), SLAZ741E (3), SLAZ758E (3), SLAZ759B
  (PMCU_ERR_14) and SLAZ763B (RST_ERR_01) summaries after both texts were read.

## MSPM0G321x, MSPM0G320x, MSPM0G121x and MSPM0G120x (SLAZ771)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ771, MSPM0G321x, MSPM0G320x, MSPM0G321x-Q1, MSPM0G320x-Q1, MSPM0G121x, MSPM0G120x Mixed-Signal Microcontrollers Errata | A (2026-10-05) | 50 |

- Part patterns `MSPM0G321x`, `MSPM0G320x`, `MSPM0G121x` and `MSPM0G120x`.
  `MSPM0G320x` and `MSPM0G120x` also fit the SLAZ742 patterns `MSPM0G3x0x`
  and `MSPM0G1x0x`; the more specific SLAZ771 patterns win, so MSPM0G3205
  finds this group and MSPM0G3507 still finds SLAZ742.
- As with SLAZ766, the literature number is SLAZ771A while the revision
  history line says "Revision A (May 2026) to Revision B (October 2026)"; we
  cite SLAZ771A and the date at the end of the range, October 5, 2026.
- Revisions A (prototypes) and B both read DEVICEID.VERSION 0 (section 6.1,
  Table 6-1), so the value alone is refused as ambiguous.
- The errata notes say GPIO_ERR_05/06, PMCU_ERR_13, RST_ERR_01,
  SYSCTL_ERR_01/05/06, SYSPLL_ERR_01 and VREF_ERR_05 no longer affect the
  device. Each has one mark in the table whose column the text extract does
  not show; they are recorded for revision A with revisions unverified. The
  notes say the same of SYSOSC_ERR_01 and SYSOSC_ERR_04, but the table marks
  both revisions; those are recorded for A and B, also unverified.
- UNICOMMI2CC_ERR_01 (2 to 3 clocks), UNICOMMUART_ERR_06 (LTOUT as well as
  RTOUT) and UNICOMMUART_ERR_10 (CLKDIV must be 0, with a workaround) differ
  from SLAZ766 and have their own summaries. RST_ERR_03, VREF_ERR_05 and
  UNICOMMUART_ERR_12 to _15 are new. The rest reuse SLAZ742H (21), SLAZ741E
  (4), SLAZ758E (3), SLAZ759B (2), SLAZ763B (PMCU_ERR_13) and SLAZ766A (10)
  summaries after both texts were read.

## MSPM0G322x and MSPM0G122x (SLAZ796)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ796, MSPM0G322x, MSPM0G122x, MSPM0G322x-Q1, MSPM0G122x-Q1 Microcontrollers Errata | - (2026-12) | 38 |

- Family `mspm0g322x`, part patterns `MSPM0G322x` and `MSPM0G122x`; the -Q1
  parts match by prefix. Neither pattern overlaps the SLAZ742 or SLAZ771
  patterns.
- First edition: the literature number has no revision letter, so the
  revision is written "-", and the sheet prints "DECEMBER 2026" with no day,
  so the date is 2026-12 and the files declare schema 0.4.
- One revision, A (prototype X-marked and RTM), reading DEVICEID.VERSION 0
  (section 5.1, Table 5-1). The functional table marks all 38 advisories.
- FLASH_ERR_10 (a stalled DMA read of NONMAIN or factory memory resumes from
  MAIN) is new. FLASH_ERR_04 also names the data bank (0x00D addresses), so
  its workaround says so. The other 36 reuse SLAZ771A summaries after both
  texts were read.

## MSPM0G511x and MSPM0G5187 (SLVSJM6)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLVSJM6, MSPM0G511x, MSPM0G5187 Microcontrollers Errata | A (2026-09) | 67 |

- Family `mspm0g511x`, part patterns `MSPM0G511x` and `MSPM0G5187`. The
  literature number starts with SLVS, but the document is the silicon errata
  sheet for these parts.
- The sheet prints "NOVEMBER 2025 - REVISED SEPTEMBER 2026"; the revision
  history names "September 31, 2026", which does not exist, so the date is
  2026-09 and the files declare schema 0.4.
- Revision letters: the functional table has the columns "Rev B (Prototype
  X-Marked Products)" and "Rev C", but Table 5-1 lists A (prototype) and B
  (RTM), both reading DEVICEID.VERSION 0. The records follow the advisory
  table; the map pairs B and C with Table 5-1 by status and marks
  `revisions` unverified (revision-map budget +1).
- BSL_ERR_02, SYSPLL_ERR_01 and USB_ERR_03 have one mark each; the text
  extract does not show its column, so it was read from TI's HTML view of
  the table, which puts it under Rev B. They are recorded for B and fixed in
  C. The other 64 are marked for both.
- The CI table check first read only the Rev C marks: the reader put the
  heading pieces above a "Rev" line after it, so "(Prototype X-" swallowed
  "Rev B". `ti_table.py` now joins a heading's lines top to bottom.
- New summaries: BSL_ERR_02 (USB DFU readback without the password),
  I2S_ERR_01, PMCU_ERR_16, UNICOMMI2CT_ERR_01 to _03, UNICOMMSPI_ERR_01,
  UNICOMMUART_ERR_08 and _11, and USB_ERR_01 to _04 (peripheral `usb_otg`,
  id key `usbotg` as on TM4C). Own wording where the text differs:
  UNICOMMUART_ERR_01 and _05, FLASH_ERR_04 (also 0x00D values), RST_ERR_02
  (4.7 kOhm with 10 nF is the compliant example), SYSOSC_ERR_04 (78 MHz with
  PDIV 0x3 and QDIV 38) and VREF_ERR_04 (COMP.CTL2.REFMODE = 0). The rest
  reuse SLAZ771A (42), SLAZ742H (COMP_ERR_06), SLAZ758E (FLASH_ERR_09),
  SLAZ759B (PMCU_ERR_14) and SLAZ766A (UNICOMMUART_ERR_02 to _04)
  summaries after both texts were read.

## MSPM0L130x-Q1 (SLAZ754)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ754, MSPM0L130x-Q1 Microcontrollers Errata | B (2025-08) | 56 |

- Family `mspm0l130xq1`. The records use the sheet's pattern
  `MSPM0L130x-Q1`; the revision map also lists MSPM0L1304-Q1, MSPM0L1305-Q1
  and MSPM0L1306-Q1, the parts the MSPM0L130x-Q1 data sheet (SLASF59A) names,
  so that a lookup for one of them does not fall to SLAZ741. So that a bare
  MSPM0L1306 still finds SLAZ741, its map now also lists MSPM0L1303 to
  MSPM0L1306, the parts the MSPM0L130x data sheet (SLASEX0) names. TI's
  orderable names for the -Q1 parts (M0L1306QRHBQ1 and so on) do not start
  with MSPM0 and are not matched.
- The sheet prints "DECEMBER 2023 - REVISED AUGUST 2025" and "Revision A (July
  2025) to Revision B (August 2025)" with no day, so the date is 2025-08 and
  the files declare schema 0.4.
- Revisions C and D both read 1 (section 5.1, Table 5-1); as on SLAZ741,
  `id_source` is unverified. The functional table marks all 56 advisories for
  both revisions; revision B of the sheet added revision D with the same
  errata as C.
- COMP_ERR_02 is printed "COMP_EER_02" in the table, so the table reader finds
  no row for it; its revisions are unverified (budget +1).
- ADC_ERR_02 (no reset option), ADC_ERR_04 (same text as ADC_ERR_02 here),
  ADC_ERR_06 (no temperature limit), CPU_ERR_01 (toggle CTL.ICACHE),
  CPU_ERR_03 (zeros fetched on SLEEP0 entry), SPI_ERR_03 (first frame shifted
  after reselection, CSCLR workaround) and TIMER_ERR_04 (disable, then
  enable) differ from the other sheets and have their own summaries. The rest
  reuse SLAZ741E (44), SLAZ742H (FLASH_ERR_04, GPIO_ERR_01), SLAZ759B
  (ADC_ERR_05) and SLAZ763B (PMCU_ERR_13, RST_ERR_01) summaries after both
  texts were read.

## MSPM0C1105, MSPM0C1106 (SLAZ761)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ761, MSPM0C1105, MSPM0C1106, MSPM0C1105-Q1, MSPM0C1106-Q1 Microcontrollers Errata | D (2026-11) | 52 |

- Family `mspm0c1105`, part patterns `MSPM0C1105` and `MSPM0C1106`; the -Q1
  parts match by prefix. The SLAZ753 map (`MSPM0C110x`) now excludes these
  two part numbers.
- The sheet prints "JULY 2025 - REVISED NOVEMBER 2026" and "Revision C
  (October 2025) to Revision D (November 2026)" with no day, so the date is
  2026-11 and the files declare schema 0.4.
- Only revision B, which reads 1 (section 6.1, Table 6-1); `id_source` is
  unverified as on SLAZ753.
- The functional table marks 52 of its 56 rows. The errata notes say
  FLASH_ERR_04, SYSCTL_ERR_02, SYSCTL_ERR_03 and UART_ERR_02 do not affect the
  device; they have no record.
- I2C_ERR_16 (STOP always sent after a data NACK) is new. UART_ERR_12 to _14
  are the plain-UART versions of SLAZ771's UNICOMMUART_ERR_12 to _14; _13 and
  _14 reuse those summaries with the UNICOMM wording dropped, and _12 has its
  own. The rest reuse SLAZ753D (37), SLAZ771A (5), SLAZ741E (FLASH_ERR_02),
  SLAZ742H (RTC_ERR_01, SYSOSC_ERR_04), SLAZ755D (RST_ERR_02) and SLAZ759B
  (PMCU_ERR_14, SYSCTL_ERR_10) summaries after both texts were read.

## MSP430G2553 (SLAZ440)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ440, MSP430G2553 Microcontroller Errata | K (2021-05-17) | 20 |

- Written from the PDF the maintainer supplied (www.ti.com is not reachable
  from here); `source.url` is TI's literature link.
- Every advisory is marked for revisions A, B and C; none is fixed. The
  revision is the package-marking letter (section 5).
- The date is the end of the revision history range ("Changes from April
  24, 2019 to May 17, 2021").
- CPU4 is listed under "Fixed by Compiler Advisories"; the compiler versions
  that work around it are recorded in `workaround.handled_by`.

## TM4C123x (SPMZ849)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPMZ849, Tiva C Series TM4C123x Microcontrollers Silicon Revisions 6 and 7 Silicon Errata | F (2016-04-30) | 73 |

- Written from the PDF the maintainer supplied; `source.url` is TI's
  literature link. Section is the advisory id (`ADC#01`).
- Part pattern `TM4C123x`. Revisions 6 and 7 come from DID0 MAJOR and MINOR
  (Table 1) and are written `1.1` and `1.2` in the revision map.
- MEM#03, MEM#04 and SYSCTL#20 affect revision 6 only and are recorded as
  fixed in 7; MEM#07, MEM#10 and MEM#11 affect revision 7 only.
- The date is the end of the revision history range ("Changes from March 31,
  2015 to April 30, 2016").
- EEPROM advisories (MEM#02 to MEM#10) use the `flash` peripheral, the ROM
  ones (MEM#11, MEM#19) `rom`, the Hibernation RTC ones `rtc`, and QEI#01
  `timer`, as the schema has no EEPROM or QEI peripheral.

## TM4C129x (SPMZ850)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPMZ850, Tiva C Series TM4C129x Microcontrollers Silicon Revisions 1, 2, and 3 Silicon Errata | G (2017-03) | 83 |

- Written from a text copy the maintainer supplied; `source.url` is TI's
  literature link. Section is the advisory id (`HIB#16`).
- The sheet prints "October 2013–Revised March 2017" and no day, so the date
  is `2017-03` and the files declare schema 0.4. No day is filled in.
- Part pattern `TM4C129x`. Revisions 1, 2 and 3 come from DID0 MAJOR and MINOR
  (Table 1: dies A0, A1, A2) and are written `0.0`, `0.1` and `0.2`.
- Each advisory's "Revision(s) Affected" line gives its revisions;
  `fixed_in_revision` is the first later revision that is not affected. ELEC#03
  affects revision 2 only. SSI#03 affects every SSI module on revision 1 and
  SSI1 only on revisions 2 and 3, so it lists all three.
- HIB#17 also applies only to date codes before 0x38 (August 2013); that is in
  its description. Its matrix mark carries that footnote (`X (1)`), which
  `ti_table.py` reads as an X.
- Peripheral choices follow TM4C123x: EEPROM advisories use `flash`, ROM ones
  `rom`, Hibernation `rtc` (or `power` for HIB#17), QEI `timer`, and debug
  unlock ones `debug`. ONEWIRE#01 uses `onewire`, added to the vocabulary in
  this change (synonym `one_wire`).
- SYSCTL#22, SYSCTL#23 (flash SysCtlClockFreqSet from TivaWare 2.1.3) and
  MEM#11 (flash EEPROMInit from TivaWare 2.1) are recorded in
  `workaround.handled_by`. EPI#01 and HIB#16 need the application to call new
  TivaWare APIs, so they are not.

## TM4C123x and TM4C129x Cortex-M4F core (SPMZ637)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPMZ637, Cortex-M4 (AT520) and Cortex-M4F (AT521) Errata Notice (ARM PR378-PRDC-011457) | 3.0 (2011-01-14) | 4 (2 per family) |

- ARM's own notice, which TI serves as SPMZ637 and lists under "Errata" on
  the TM4C product pages; SPMZ849F and SPMZ850G send readers to it for the
  core advisories. It names no TI part, so its two errata are recorded under
  both TM4C families (`data/ti/tm4c123/errata-spmz637.yaml` and
  `data/ti/tm4c129/errata-spmz637.yaml`), with part patterns `TM4C123x` and
  `TM4C129x`.
- The notice has no literature-number revision letter: `document_revision`
  is its "Document Revision 3.0" and the date its "Date of Issue:
  14-Jan-2011" (TI's product page shows "v3, Dec 15, 2011"; the document's
  own date is used). `ti_freshness.py` reads that revision line for it.
- `vendor_ref` is `Arm <number>` as on the ST records of the same errata;
  `source.section` is the number (the notice has no numbered sections);
  record ids are `ti-<family>-core-arm<number>`. The number is also a tag
  (`arm-752770`).
- The notice gives core revisions: 752770 is present in r0p0 and r0p1 and
  open, 740454 (performance only) in r0p0 and fixed in r0p1. None of the TI
  documents read here (SPMZ849F, SPMZ850G, the TM4C product pages; the
  datasheet's CPUID register page was out of reach of the text extractor)
  says which core revision a TM4C part carries. Both records list every
  silicon revision the family's map covers (6 and 7; 1, 2 and 3) and mark
  `affected_silicon_revisions` unverified; 740454's summary says that it
  applies only to an r0p0 core. `source_tables.py` compares the records'
  revisions with the core revisions, so the difference is printed as a note.
- SPMZ864 (TM4C123BH6ZRB, TM4C123GH6ZRB, March 2023) is filed as errata on
  TI's site but is a manual update sheet: the ZRB MicroStar Junior BGA package
  is discontinued and replaced by the pin-compatible NMR nfBGA package. It has
  no silicon advisories, so it has no records; those parts keep the TM4C123x
  data.

## RM48x (SPNZ196, SPNZ223)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPNZ196, RM48x Microcontroller Silicon Revision C Silicon Errata | G (2016-05) | 51 |
| SPNZ223, RM48x Microcontroller Silicon Revision D Silicon Errata | B (2016-05) | 46 |

- Written from text copies the maintainer supplied; `source.url` is TI's
  literature link. Section is the advisory id as printed (`CORTEX-R4#26`,
  `DEVICE#B053`); the ARM erratum number of a CORTEX-R4 advisory is a tag
  (`arm-577077`).
- Each Hercules sheet covers one silicon revision, named on its cover, and
  has no revision matrix. `ti_table.py` reads the "Known Design Exceptions to
  Functional Specifications" table of such a sheet and gives every row the
  cover's revision, so the cross-check compares each record with that list.
- An advisory listed on both sheets has the same text on both and one record
  per sheet (ids `ti-rm48-revc-...` and `ti-rm48-revd-...`). SPNZ223B Table 1
  says DEVICE#B064, DEVICE#B071, PBIST#4, SSWF021#44 and STC#31 are fixed in
  D, so their revision C records give `fixed_in_revision: D`.
- Both sheets print "Revised May 2016" and no day: dates are `2016-05`
  (schema 0.4).
- The revision map lists C and D with no id value: section 2 shows the device
  revision code only in example markings and never says which code is which
  revision, so `revisions` and `id_source` are unverified.
- Peripherals: CORTEX-R4 core advisories use `core`, or `debug` when only a
  debugger or the ETM is affected; ETM_R4, DMM, the RTP (DEVICE#B065) and the
  debug access port use `debug`; EMIF `fsmc`; FMC (the flash wrapper) `flash`;
  DCC, GCM, SYS#046 and the SSWF021 PLL advisories `clock`; MibSPI `spi`;
  N2HET `timer`; PBIST `ram`; STC `core`; MCRC `crc`; USB `usbd`. VIM#27 uses
  `interrupt`, added to the vocabulary in this change (synonyms `vim`, `nvic`).
- PBIST#4 and STC#31 name `errata_PBIST_4()` from HALCoGen 3.08.00, recorded
  in `workaround.handled_by`.

## TMS570LS12x/11x (SPNZ199, SPNZ218)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPNZ199, TMS570LS12x/11x Microcontroller Silicon Revision B Silicon Errata | F (2016-05) | 49 |
| SPNZ218, TMS570LS12x/11x Microcontroller Silicon Revision C Silicon Errata | C (2016-05) | 44 |

- Read the same way as RM48x above: one sheet per revision, one record per
  sheet for each advisory (ids `ti-tms570ls12-revb-...`, `...-revc-...`), and
  the five errata SPNZ218C Table 1 lists as fixed in C carry
  `fixed_in_revision: C` on their B records. Dates are `2016-05`.
- Part patterns `TMS570LS12x` and `TMS570LS11x`. Section 2 says the silicon
  revision is the letter after the device number in the marked part number
  (TMS570LS1227x), so the map's id values are `B` and `C`.
- Advisories shared with RM48x have the same text on both device's sheets
  and the same summaries here. The device has no USB, and adds seven FlexRay
  (ERAY) and two FlexRay Transfer Unit (FTU) advisories; they use `flexray`,
  added to the vocabulary in this change (synonym `eray`). The FlexRay
  advisories also carry their FLEXRAY number as a tag (`flexray-52`).

## TMS320F2837xD (SPRZ412)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPRZ412, TMS320F2837xD Dual-Core Real-Time MCUs Silicon Errata | N (2024-05-15) | 59 |

- Written from the PDF the maintainer supplied; `source.url` is TI's
  literature link. The advisories have no ids, so records have no
  `vendor_ref`; `source.section` is the chapter that holds the advisory (3.2
  for revision C, 4.2 for B, 5.2 for A, 6.2 for 0) and `titles/SPRZ412.yaml`
  gives each record's title in Table 1-2.
- Revisions 0, A, B and C come from REVID (0x5D00C, Table 2-1); 0 and A share
  `0x0000`. Each record's revisions are its "Yes" columns, and
  `fixed_in_revision` is the next revision.
- The date is the end of the revision history range ("Changes from March 2,
  2023 to May 15, 2024"). The usage notes (section 3.1) are not advisories and
  are left out.
- Peripherals: SDFM is `dfsdm`, eQEP `timer`, ePWM and HRPWM `pwm`, CMPSS
  `comparator`, DCAN `can`, McBSP `spi`, boot ROM and SYS/BIOS in ROM `rom`,
  HWBIST, FPU and ePIE `core`, and the CLB a new `clb` key.

## TMS320F28004x (SPRZ439)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SPRZ439, TMS320F28004x Real-Time MCUs Silicon Errata | I (2026-08-31) | 44 |

- Written from the PDF the maintainer supplied, the same way as SPRZ412:
  no `vendor_ref`, `source.section` is the chapter (3.2 for revision D, 5.2
  for A, 6.2 for 0; revision B has no advisories of its own) and
  `titles/SPRZ439.yaml` gives each record's title in Table 1-2.
- Revisions 0, A, B and D come from REVID (0x5D00C, Table 2-1); there is no
  revision C, so `fixed_in_revision` after B is D.
- The date is the end of the revision history range ("Changes from February
  23, 2024 to August 31, 2026"). The usage notes (section 3.1) are left out.
- Peripherals as for SPRZ412, plus FSI a new `fsi` key, LIN `usart` (synonym
  `lin`), PGA `opamp` (synonym `pga`), DCC, PLL, INTOSC and XTAL `clock`, the
  BOR `reset`, VDD supply and LPM `power`, and the CLKSRCCTL1 restriction
  ("SYSTEM") `clock`.

## CC2640R2F (SWRZ085)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SWRZ085, CC2640R2F SimpleLink Bluetooth 5.1 Low Energy Wireless MCU Silicon Revisions F, G | A (2020-01) | 9 |

- Written from the PDF the maintainer supplied. The sheet prints only
  "Revised January 2020", so the date is month-only (schema 0.4). Table 1
  marks all nine advisories for F and G. `vendor_ref` and `source.section`
  are the advisory numbers as printed ("Advisory 01" and so on);
  `ti_table.yes_matrix` keys Table 1 by those numbers and reads its column
  "F, G" as both revisions.
- Peripherals: the SSI slave advisories `spi`, the XOSC_HF/RCOSC_HF switch
  `clock`, Sensor Controller VDDR recharge and the BOD lock-up `power`, the
  BLE modem and RF core advisories `radio`, and RESET_SRC `reset`.

## CC1352R (SWRZ077) and CC2652R (SWRZ080)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SWRZ077, CC1352R SimpleLink Wireless MCU Device Revision E | C (2020-12-02) | 20 |
| SWRZ080, CC2652R SimpleLink Wireless MCU Device Revision E/F | D (2023-06-12) | 20 |

- Written from the PDFs the maintainer supplied. The dates are the ends of the
  revision history ranges. `vendor_ref` and `source.section` are the advisory
  ids (Radio_01, PKA_01 and so on); `ti_table.yes_matrix` keys these sheets by
  id, and reads the CC2652R column "E/F" as both revisions.
- Table 1-1 marks every advisory for the only revision column, and each
  advisory says "Revision E (F) and earlier"; no later revision exists, so
  `fixed_in_revision` is null.
- The revision is identified only by the device revision code in the package
  marking (E is PG2.1, F is PG3.0, functionally equivalent). The CC2652R map
  excludes CC2652RB, CC2652R7 and CC2652RSIP, which have their own errata.
- Peripherals: PKA `crypto` (new synonym `pka`), the CPU and SysTick advisories
  `core`, the shutdown bootloader advisory `rom`, POR and reset-source
  advisories `reset`, IOC `gpio`, GPTM `timer`. `handled_by` names the SDK
  version the document gives (`simplelink-cc13x2-sdk`, `simplelink-cc26x2-sdk`,
  `simplelink-cc13xx-cc26xx-sdk`), TI-RTOS, IAR and Sensor Controller Studio.

## AM13E230x (SLAZ778)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ778, AM13E230x Silicon Revisions A, 0 Errata | A (2026-11-13) | 24 |

- Written from the PDF the maintainer supplied. The date is the end of the
  revision history range ("Changes from March 30, 2026 to November 13, 2026").
- `vendor_ref` and `source.section` are the ids of Table 1-1; the advisory
  section spells two of them UNICOMMI2CC_ERR_01 and _02, the table
  UNICOMMI2C_ERR_01 and _02. `ti_table.yes_matrix` reads the table's "YES"
  and "NO" marks and takes the id from the module column.
- LFOSC_ERR_01 and XTAL_ERR_01 affect revision 0 only, so they are fixed in A.
- Revisions come from USERID.MAJORREV (0x60111008): 0 and 1.
- Peripherals: UNICOMM I2C, SPI and UART `i2c`, `spi`, `usart`; KEYSTORE and
  AES `crypto`; DEBUGSS and MTB `debug`; PGA `opamp`; LFOSC, SYSPLL and XTAL
  `clock`; RST `reset`.

## MSP430FR2355 (SLAZ695)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ695, MSP430FR2355 Microcontroller Errata | J (2021-08-27) | 13 |

- Written from the PDF the maintainer supplied; `source.url` is TI's
  literature link.
- One revision, B, read from the package marking or the TLV hardware revision
  (section 5.3, 20h).
- The date is the end of the revision history range ("Changes from May 19,
  2021 to August 27, 2021"); the page footers say "Revised September 2021".
- CPU21, CPU22 and CPU40 are "Fixed by Compiler"; `workaround.handled_by`
  lists the compiler versions and options the document gives, including
  "not affected" entries.

## MSP430FR5994 (SLAZ681), FR5964, FR5992 and FR5962

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ681, MSP430FR5994 Microcontroller Errata | O (2021-08-25) | 20 |
| SLAZ682, MSP430FR5964 Microcontroller Errata | L (2021-08-25) | 20 |
| SLAZ685, MSP430FR5992 Microcontroller Errata | L (2021-08-25) | 20 |
| SLAZ686, MSP430FR5962 Microcontroller Errata | L (2021-08-25) | 20 |

- SLAZ682L, SLAZ685L and SLAZ686L (MSP430FR5964, MSP430FR5992,
  MSP430FR5962) were added later from TI's HTML viewer (tables, TLV table,
  revision history "Changes from August 5, 2021 to August 25, 2021") with
  the ADC67 text (lot trace code limit 87XXXXX). They list the same 20
  advisories for revision C (21h) as SLAZ681O and reuse its records.
- Written from the PDF the maintainer supplied; `source.url` is TI's
  literature link.
- One revision, C, read from the package marking or the TLV hardware revision
  (section 5.3, 21h).
- The date is the end of the revision history range ("Changes from May 11,
  2021 to August 25, 2021").
- ADC67 is a "Preprogrammed Software" advisory about TLV calibration data;
  CPU21, CPU22 and CPU40 are "Fixed by Compiler" with the same tool entries as
  SLAZ695.

## MSP430F5529 (SLAZ314)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ314, MSP430F5529 Microcontroller Errata | AD (2021-05-19) | 85 |

- Written from the PDF the maintainer supplied; `source.url` is TI's
  literature link.
- Eight revisions (C, D, E, F, G, H, I, K) from the package marking or the TLV
  hardware revision (section 5.3, 12h to 19h).
- The tables print the eight "Rev X" headings over 16 lines; `ti_table.py`
  now looks up to 24 lines above "Errata Number" for them. `ti_freshness.py`
  reads two-letter revisions ("SLAZ314AD").
- The date is the end of the revision history range ("Changes from April 24,
  2019 to May 19, 2021").
- BSL advisories use `rom`, MPY32 uses `mathacl`, USB uses `usbd`; PMM11 and
  PMM12 (DCO overshoot on MCLK and SMCLK) use `clock`.

## MSP430 sheets from TI's document viewer

The MSP430 sheets below were added without a maintainer-supplied PDF. TI
publishes every MSP430 errata sheet twice: as the PDF that `source.url` cites
and as HTML in TI's document viewer (www.ti.com/document-viewer/lit/html/),
both at the same literature number and revision.

- The advisory tables (sections 1 to 4) were read from the HTML version, where
  each cell of the revision matrix is its own table cell with or without a
  check mark. A text extract of the PDF loses the column of a single mark, so
  the HTML is the more reliable reading. `importers/source_tables.py` then
  compares every record with the PDF's own tables on each pull request.
- The advisory text (section 6), the hardware revision values (section 5.3)
  and the revision history came from the PDF.
- MSP430 advisory ids and their text repeat from sheet to sheet. A record
  reuses the summary of the same id from SLAZ314AD (F5xx), SLAZ681O (FR5xx),
  SLAZ695J (FR2xx/FR4xx) or SLAZ440K (G2xx), in that order of preference for
  the nearest family, only after the new sheet's text for that id was read
  and says the same; otherwise the record has a summary of its own, noted in
  the sheet's section.
- Record ids follow the existing MSP430 files: one record per advisory per
  sheet, `ti-<family>-<peripheral>-<advisory>`, with the family named after
  the device (`msp430f5527`). `fixed_in_revision` is the next revision after
  the last one an advisory marks.
- `tests/query/test_ti_msp430_sheets_data.py` holds each sheet's tables as
  expected data and checks every record against them.

### MSP430F552x, MSP430F5519 (SLAZ306 to SLAZ313)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ306, MSP430F5519 Microcontroller Errata | AC (2021-05-19) | 80 |
| SLAZ307, MSP430F5521 Microcontroller Errata | AD (2021-05-19) | 85 |
| SLAZ308, MSP430F5522 Microcontroller Errata | AD (2021-05-19) | 85 |
| SLAZ309, MSP430F5524 Microcontroller Errata | AE (2021-05-19) | 85 |
| SLAZ310, MSP430F5525 Microcontroller Errata | AD (2021-05-19) | 85 |
| SLAZ311, MSP430F5526 Microcontroller Errata | AE (2021-05-19) | 85 |
| SLAZ312, MSP430F5527 Microcontroller Errata | AD (2021-05-19) | 85 |
| SLAZ313, MSP430F5528 Microcontroller Errata | AE (2021-05-19) | 85 |

- Each sheet covers one device and has the same eight silicon revisions as
  SLAZ314 (C, D, E, F, G, H, I, K; TLV hardware revision 12h to 19h, no J).
  The dates are the end of each revision history range ("Changes from April
  24, 2019 to May 19, 2021").
- SLAZ307 to SLAZ313 list the same 85 advisories with the same marks as
  SLAZ314AD, and their advisory text says the same, so every record reuses the
  SLAZ314AD summary. SLAZ306 (MSP430F5519, which has no ADC12_A) lists the
  same advisories without ADC25, ADC27, ADC29, ADC42 and ADC69.

### MSP430F5513 to MSP430F5517 (SLAZ302 to SLAZ305)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ302, MSP430F5513 Microcontroller Errata | AC (2021-05-19) | 80 |
| SLAZ303, MSP430F5514 Microcontroller Errata | AC (2021-05-19) | 80 |
| SLAZ304, MSP430F5515 Microcontroller Errata | AC (2021-05-19) | 80 |
| SLAZ305, MSP430F5517 Microcontroller Errata | AC (2021-05-19) | 80 |

- These sheets list the same 80 advisories with the same marks as SLAZ306,
  for revisions C to K, and their text says the same, so every record reuses
  the SLAZ314AD summary. The dates are the end of the revision history range
  ("Changes from April 24, 2019 to May 19, 2021").

### MSP430F5507 to MSP430F5510 (SLAZ298 to SLAZ301)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ298, MSP430F5507 Microcontroller Errata | AC (2021-08-27) | 66 |
| SLAZ299, MSP430F5508 Microcontroller Errata | AD (2021-08-27) | 67 |
| SLAZ300, MSP430F5509 Microcontroller Errata | AD (2021-08-27) | 67 |
| SLAZ301, MSP430F5510 Microcontroller Errata | AD (2021-08-27) | 67 |

- These sheets cover four silicon revisions, C to F (TLV hardware revision
  12h to 15h). The dates are the end of each revision history range: "Changes
  from July 14, 2021 to August 27, 2021" in SLAZ298, SLAZ299 and SLAZ301,
  "Changes from May 19, 2021 to August 27, 2021" in SLAZ300. That last
  change added TB25.
- SLAZ299 to SLAZ301 list the same 67 advisories with the same marks;
  SLAZ298 (MSP430F5507) lists the same set without COMP10.
- Nine advisories have no record elsewhere in data/ti/msp430*, so their
  summaries were written from the SLAZ301 text and checked against the other
  three sheets: ADC30, ADC31, ADC39, PORT30, UCS6, UCS7, UCS9, UCS10 and UCS11.
  CPU46 and TB25 reuse the SLAZ681O summaries; the rest reuse SLAZ314AD.
- The sheets describe ADC42 and ADC69 with ADC12 register names (ADC12BUSY,
  ADC12SSELx, CSCTL4.SMCLKOFF) although these parts have an ADC10_A and a UCS.
  The records follow the sheets and do not correct them.
- BSL6 is marked for revisions D and E only, so its fixed_in_revision is F
  even though revision C is not marked either.

### MSP430F5419A, MSP430F5436A to MSP430F5438A (SLAZ282, SLAZ286, SLAZ288, SLAZ290)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ282, MSP430F5419A Microcontroller Errata | AC (2021-05-11) | 74 |
| SLAZ286, MSP430F5436A Microcontroller Errata | AC (2021-05-11) | 74 |
| SLAZ288, MSP430F5437A Microcontroller Errata | AC (2021-05-11) | 74 |
| SLAZ290, MSP430F5438A Microcontroller Errata | AC (2021-05-11) | 74 |

- The four sheets list the same 74 advisories with the same marks, for
  revisions B to H. The dates are the end of the revision history range
  ("Changes from April 24, 2019 to May 11, 2021").
- Section 5.3 says these devices do not support reading the hardware revision
  from memory, so the revision maps use the package marking letter, as the
  MSP430G2553 map does. SLAZ290 also covers the MSP430F5438A-EP, so that part
  is in its records and map.
- Eleven rows (ADC27, FLASH37, PMM10, PMM17, SYS10, SYS12, TAB23, UCS6, UCS9,
  UCS10, USCI30) mark revisions B, C, D, E and G but not F or H. The records
  list exactly the marked revisions; fixed_in_revision is H, the revision after
  the last mark, even though F is not marked either.
- New summaries: EEM8, TA20, and FLASH35, whose F54xxA text differs from the
  F55xx one (MSB of the 32-bit word, vectors below 0x8000, application report
  SLAA470). The UCS advisories reuse the SLAZ301AD summaries; the rest reuse
  SLAZ314AD after both texts were read.

### MSP430F5502, F5503, F5506, F5237, F5254, F5257, F5335, F5637

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ293, MSP430F5502 Microcontroller Errata | AC (2021-08-27) | 62 |
| SLAZ294, MSP430F5503 Microcontroller Errata | AC (2021-08-27) | 62 |
| SLAZ297, MSP430F5506 Microcontroller Errata | AC (2021-08-27) | 66 |
| SLAZ534, MSP430F5257 Microcontroller Errata | U (2021-08-27) | 40 |
| SLAZ537, MSP430F5254 Microcontroller Errata | U (2021-08-27) | 37 |
| SLAZ543, MSP430F5237 Microcontroller Errata | T (2021-05-11) | 38 |
| SLAZ275, MSP430F5335 Microcontroller Errata | AB (2021-09-02) | 49 |
| SLAZ322, MSP430F5637 Microcontroller Errata | AD (2021-09-02) | 54 |

- SLAZ297 lists the same advisories and marks as SLAZ298; SLAZ293 and SLAZ294
  list those of SLAZ301 without its five ADC advisories. All three cover
  revisions C to F and reuse the SLAZ301AD and SLAZ314AD summaries. SLAZ297 and SLAZ534 word ADC42 and ADC69 with ADC12 register
  names, as SLAZ301 does.
- SLAZ543, SLAZ537 and SLAZ534 cover one revision each (C at TLV 12h, B at
  20h, B at 20h), so fixed_in_revision is empty for every record.
- SLAZ275 and SLAZ322 cover revisions D (TLV 22h) and E (23h). The dates are
  the end of the revision history range ("Changes from August 27, 2021 to
  September 2, 2021").
- New summaries: DAC5, PMM26, PORT17 and RTC16 (from SLAZ322, also checked
  against SLAZ275 for the last three), LDO1 (SLAZ275) and PORT33 (SLAZ543).
  BSL6 and BSL7 appear in the MSP430F5335 sheet although that part has no USB;
  the records follow the sheet.

### MSP430F5418, F5419, F5436, F5437

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ279, MSP430F5418 Microcontroller Errata | AA (2021-05-11) | 118 |
| SLAZ281, MSP430F5419 Microcontroller Errata | AA (2021-05-11) | 118 |
| SLAZ285, MSP430F5436 Microcontroller Errata | AA (2021-05-11) | 118 |
| SLAZ287, MSP430F5437 Microcontroller Errata | AA (2021-05-11) | 118 |

- These are the sheets of the parts without the A suffix. All four list the
  same 118 advisories for revisions N and L, and section 5.3 gives both
  revisions the TLV hardware revision 10h, so the revision maps give both the
  value `0x10` and a value read from the chip names both revisions.
- The tables list Rev N before Rev L and nothing in the sheets says which is
  newer. The maps list L first (TI revision letters advance through the
  alphabet, and FLASH28 says the default core level was changed, which fits a
  fix in the later revision) and mark `revisions` unverified. FLASH28 and SYS8
  are the only advisories that mark one revision (L); their
  `fixed_in_revision` is N and is marked unverified for the same reason. Every
  other advisory marks both revisions, so its `fixed_in_revision` is empty.
- SLAZ279AA and SLAZ281AA tables were read from TI's HTML version. TI's
  document viewer has no HTML version of SLAZ285AA and SLAZ287AA (it serves
  the PDF), so their tables were read from the PDF: every row has two check
  marks except FLASH28 and SYS8, which have one whose column the extracted
  text does not show. It is taken as L, as in the HTML tables of SLAZ279AA and
  SLAZ281AA, and the CI table check reported both sheets as matching their
  summary tables.
- 70 summaries reuse the SLAZ290AC records after both texts were read (the
  revision history entry is the same, "Changes from April 24, 2019 to May 11,
  2021"). 48 are new, written from SLAZ279AA: ADC20, ADC21, ADC24, CPU15,
  CPU16, CPU18, CPU20, CPU24, CPU25, CPU36, DMA5, DMA6, EEM4, EEM5, EEM6,
  FLASH28 to FLASH32, JTAG17, PMM1 to PMM3, PMM5 to PMM8, PORT13, PORT14, RTC2,
  SYS1 to SYS9, SYS13, TB20, TB21, UCS1, UCS2, UCS4, UCS5 and UCS13. The other
  three sheets reuse the SLAZ279AA records after their texts were read.
- RTC2 gives the RTC base as 0x04A0 and then points to a datasheet base of
  0x049F, the top of the mirrored range; the record states only the mirroring.

### MSP430F5304, F5308, F5324, F5325, F5338, F5635, F6438

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ264, MSP430F5304 Microcontroller Errata | AB (2021-08-27) | 62 |
| SLAZ265, MSP430F5308 Microcontroller Errata | AC (2021-08-27) | 63 |
| SLAZ268, MSP430F5324 Microcontroller Errata | AB (2021-05-19) | 77 |
| SLAZ269, MSP430F5325 Microcontroller Errata | AB (2021-05-19) | 77 |
| SLAZ320, MSP430F5635 Microcontroller Errata | AC (2021-09-02) | 53 |
| SLAZ327, MSP430F6438 Microcontroller Errata | AC (2021-09-02) | 52 |
| SLAZ447, MSP430F5338 Microcontroller Errata | AB (2021-09-02) | 50 |

- SLAZ268 and SLAZ269 cover revisions C to K (TLV 12h to 19h) and reuse the
  SLAZ314AD summaries (LDO1 the SLAZ275AB one) after both texts were read.
  ADC29 marks revision E only, so its records name E alone with
  fixed_in_revision F, as the table shows; BSL6 marks F to H.
- SLAZ265 (revisions C to F, TLV 12h to 15h) lists the SLAZ301 advisories
  without SYS18 and the USB ones, plus LDO1, and reuses the SLAZ301AD
  summaries. SLAZ264 (MSP430F5304, same revisions) lists those of SLAZ265
  without COMP10.
- SLAZ320, SLAZ327 and SLAZ447 cover revisions D (TLV 22h) and E (23h) and
  reuse the SLAZ322AD summaries (LDO1 the SLAZ275AB one). SLAZ320 lists the
  SLAZ322 advisories without DAC5, SLAZ447 those of SLAZ275 plus DAC5, and
  SLAZ327 those of SLAZ447 plus LCDB5 and LCDB6.
- TI's document viewer has no HTML version of SLAZ327AC (it serves the PDF),
  so its tables were read from the PDF. Every row has two check marks except
  ADC25, BSL6 and BSL7, which have one whose column the extracted text does
  not show. It is taken as D, as in the HTML tables of SLAZ320AC, SLAZ322AD
  and SLAZ447AB; the CI table check (source_tables.py --fetch) reported
  SLAZ327 as matching its summary table.
- New summaries: LCDB5 and LCDB6 (SLAZ327). The sheet names the LCD_B
  registers in LCDB6 LCDCVCTL and LCDCCTL0; the record keeps those names as
  printed.

### MSP430FR59691, F6779A, FG437, FG438, F438, FE425, AFE251

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ601, MSP430FR59691 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ597, MSP430F6779A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ363, MSP430FG437 Microcontroller Errata | L (2021-05-17) | 19 |
| SLAZ364, MSP430FG438 Microcontroller Errata | L (2021-05-17) | 19 |
| SLAZ354, MSP430FE425 Microcontroller Errata | J (2021-05-19) | 17 |
| SLAZ210, MSP430F438 Microcontroller Errata | I (2021-05-17) | 18 |
| SLAZ112, MSP430AFE251 Microcontroller Errata | I (2021-05-11) | 12 |

- All seven sheets' tables were read from TI's HTML document viewer and the
  advisory text from the PDF of the same revision. Where the viewer's copy of
  a table lost its check marks (SLAZ354 CPU4), the marks were counted in the
  PDF.
- SLAZ601 (revisions F, G, H = TLV 30h, 31h, 40h) reuses the SLAZ681O
  summaries and, for COMP10, DMA7, EEM19, EEM23 and JTAG27, the SLAZ314AD
  ones (SLAZ695's EEM23 has a breakpoint clause SLAZ601 lacks). 25 summaries
  are new, among them ADC67: SLAZ601 exempts lot trace codes above 88XXXXX,
  where SLAZ681 says 87XXXXX, so it gets its own record. PMM24 marks G and F
  only, so its fixed revision is H.
- SLAZ597 (revisions B and C = TLV 10h and 12h) reuses the SLAZ327AC
  summaries, SLAZ601Z for the eUSCI and AES advisories, SLAZ301AD for ADC39
  and SLAZ279AA for CPU36. New: AUXPMM2, BSL14, DMA9, PORT26, SD3, USCI36,
  USCI37. DMA9 marks revision B only.
- SLAZ363, SLAZ364 and SLAZ210 (revisions B to E) and SLAZ354 (revisions E,
  G, H, I, K) and SLAZ112 (revision A) are for parts with no memory-mapped
  hardware revision, so the maps use the package-marking letter. The timer,
  CPU4, EEM20, BCL12 and XOSC5 summaries reuse the SLAZ440K ones; ADC25
  reuses SLAZ279AA. SLAZ364 and SLAZ210 list the same advisories as SLAZ363
  (SLAZ210 without OA1) with the same text and reuse its new summaries.
- XOSC5 is marked for revision E only and DAC4 and US14 for revision B only
  in SLAZ363, SLAZ364 and SLAZ210; the records follow the tables. The CI
  table check reported all seven sheets as matching their summary tables.
- SLAZ354 MPY2: the HTML table marks revisions H and E but not G, I or K,
  so its fixed revision is I. A text extraction of the PDF did not show the
  mark columns, but the CI table check (source_tables.py --fetch) read the
  PDF table and reported SLAZ354 as matching, so no field is marked
  unverified. The ESP430CE1 advisories (ESP1 to ESP5) use the peripheral
  class dsp and MPY2 mathacl, as MPY1 elsewhere.
- SLAZ112 FLASH27 prints the register as FLCTL1; the record keeps the
  printed name.

### MSP430FE42x, FE42x2 and FE42xA (SLAZ351 to SLAZ359, SLAZ449)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ351, MSP430FE423 Microcontroller Errata | K (2021-05-19) | 17 |
| SLAZ352, MSP430FE4232 Microcontroller Errata | G (2021-05-19) | 11 |
| SLAZ353, MSP430FE4242 Microcontroller Errata | G (2021-05-19) | 11 |
| SLAZ355, MSP430FE4252 Microcontroller Errata | G (2021-05-19) | 11 |
| SLAZ357, MSP430FE427 Microcontroller Errata | J (2021-05-19) | 17 |
| SLAZ358, MSP430FE4272 Microcontroller Errata | G (2021-05-19) | 11 |
| SLAZ449, MSP430FE423A Microcontroller Errata | G (2021-05-11) | 11 |
| SLAZ356, MSP430FE425A Microcontroller Errata | G (2021-05-11) | 11 |
| SLAZ359, MSP430FE427A Microcontroller Errata | G (2021-05-11) | 11 |

- Found through each part's product page or a search for the part's
  errata. The tables, section 5.3 and the revision histories were read from
  each PDF. The advisory texts were compared on SLAZ196I (MSP430F423, same
  advisories). The date is the end date of the newest revision-history
  entry ("Changes from May 29, 2018 to May 11, 2021" or "... to May 19,
  2021").
- Section 5.3 says the devices do not support reading the hardware
  revision from memory, so the maps use the package-marking letter. The
  FE4232, FE4242, FE4252 and FE4272 sheets have one revision column (C), the
  FE423A, FE425A and FE427A sheets one (B), and the FE423 and FE427 sheets
  five (K, I, H, G, E), as the MSP430FE425 sheet (SLAZ354J).
- MPY2 has two marks in the FE423 and FE427 tables; TI's HTML version of
  both tables puts them under revisions H and E, as in SLAZ354J. Every
  other advisory is marked for every revision.
- All summaries are reused: ESP1 to ESP5, SD1, SD2, MPY2, FLL3, US15 and
  WDG2 from SLAZ354J; TA12, TA16, TA21, TAB22, EEM20 and CPU4 from SLAZ440K.

### MSP430F41x, F4132, F42x, F42xA (SLAZ190 to SLAZ203, SLAZ448)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ190, MSP430F412 Microcontroller Errata | G (2021-05-11) | 10 |
| SLAZ191, MSP430F413 Microcontroller Errata | G (2021-05-11) | 10 |
| SLAZ192, MSP430F4132 Microcontroller Errata | L (2021-05-11) | 29 |
| SLAZ196, MSP430F423 Microcontroller Errata | I (2021-05-19) | 17 |
| SLAZ197, MSP430F425 Microcontroller Errata | I (2021-05-19) | 17 |
| SLAZ201, MSP430F427 Microcontroller Errata | I (2021-05-19) | 17 |
| SLAZ203, MSP430F427A Microcontroller Errata | G (2021-05-11) | 11 |
| SLAZ448, MSP430F423A Microcontroller Errata | G (2021-05-11) | 11 |
| SLAZ199, MSP430F425A Microcontroller Errata | G (2021-05-11) | 11 |

- Found through each part's product page or a search for the part's
  errata. The tables, section 5.3 and the revision histories were read from
  each PDF, the advisory texts from SLAZ190G, SLAZ192L and SLAZ196I (the
  other sheets list the same advisories). The date is the end date of the
  newest revision-history entry ("Changes from ... to May 11, 2021" or
  "... to May 19, 2021").
- Section 5.3 says the devices do not support reading the hardware
  revision from memory, so the maps use the package-marking letter. The
  F41x, F4132 and F42xA sheets have one revision column (C, A and B); the
  F423, F425 and F427 sheets have five (K, I, H, G, E).
- In the F423, F425 and F427 tables MPY2 has two marks. The PDF text does
  not show their columns; TI's HTML version of each table puts them under
  revisions H and E, which matches the MSP430FE425 sheet (SLAZ354J)
  already in the data. Every other advisory is marked for every revision.
- Reused summaries, after comparing the advisory texts: TA12, TA16, TA21,
  TAB22, EEM20, CPU4, USCI20, USCI22 to USCI26, USCI30, USCI34, USCI35,
  USCI40 and XOSC5 from SLAZ440K; FLASH24, FLASH27, CPU19 and XOSC8 from
  SLAZ164O; TA18 from SLAZ112I; ESP1 to ESP5, SD1, SD2, MPY2, FLL3, US15
  and WDG2 from SLAZ354J; XOSC9 from SLAZ363L; PORT3 from SLAZ125F. XOSC7
  (written from SLAZ190G) and FLASH19, LCDA3, LCDA5, LCDA7 and USCI28
  (written from SLAZ192L) are new summaries.

### MSP430F43x, F43x1, F44x, F44x1 (SLAZ204 to SLAZ216)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ204, MSP430F435 Microcontroller Errata | H (2021-05-11) | 22 |
| SLAZ206, MSP430F436 Microcontroller Errata | H (2021-05-11) | 22 |
| SLAZ207, MSP430F4361 Microcontroller Errata | H (2021-05-11) | 17 |
| SLAZ208, MSP430F437 Microcontroller Errata | H (2021-05-11) | 22 |
| SLAZ209, MSP430F4371 Microcontroller Errata | H (2021-05-11) | 17 |
| SLAZ212, MSP430F447 Microcontroller Errata | H (2021-05-11) | 22 |
| SLAZ213, MSP430F4491 Microcontroller Errata | H (2021-05-11) | 17 |
| SLAZ214, MSP430F448 Microcontroller Errata | H (2021-05-11) | 22 |
| SLAZ215, MSP430F4481 Microcontroller Errata | H (2021-05-11) | 17 |
| SLAZ216, MSP430F449 Microcontroller Errata | H (2021-05-11) | 22 |

- Found through each part's product page or a search for the part's
  errata. The tables, section 5.3 and the revision histories were read from
  each PDF; every revision history ends "Changes from October 9, 2019 to
  May 11, 2021", so 2021-05-11 is used. The advisory texts were read on
  SLAZ206H (MSP430F436) and compared with the records reused.
- Section 5.3 says the devices do not support reading the hardware
  revision from memory, so the maps use the package-marking letter. The
  F43x and F43x1 sheets have three revision columns (J, I, H); the F44x and
  F44x1 sheets one (G).
- XOSC5 has a single mark in the F43x and F43x1 tables; TI's HTML version
  of each table puts it under revision J, as in the MSP430F438 sheet
  (SLAZ210I), where it is marked for the newest revision only. Every other
  advisory is marked for every revision. The sheets list no debug-only
  advisories.
- ADC13 is a new summary written from SLAZ206H; the other advisories reuse
  existing records (ADC9, ADC10 and TB14 from SLAZ135J; US13 from
  SLAZ128H; ADC18, ADC25, TB2, TB16, TB24, US14 and XOSC9 from SLAZ363L;
  MPY2, FLL3, US15 and WDG2 from SLAZ354J; PORT3 from SLAZ125F; TA12,
  TA16, TA21, TAB22, CPU4 and XOSC5 from SLAZ440K).

### MSP430F11x1A, F112x, F113x, F12x, F12x2 (SLAZ125 to SLAZ133)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ125, MSP430F1101A Microcontroller Errata | F (2021-05-11) | 10 |
| SLAZ126, MSP430F1111A Microcontroller Errata | F (2021-05-11) | 10 |
| SLAZ127, MSP430F1121A Microcontroller Errata | F (2021-05-11) | 10 |
| SLAZ128, MSP430F1122 Microcontroller Errata | H (2021-05-11) | 13 |
| SLAZ129, MSP430F1132 Microcontroller Errata | H (2021-05-11) | 13 |
| SLAZ130, MSP430F122 Microcontroller Errata | G (2021-05-11) | 13 |
| SLAZ131, MSP430F1222 Microcontroller Errata | H (2021-05-11) | 13 |
| SLAZ132, MSP430F123 Microcontroller Errata | G (2021-05-11) | 13 |
| SLAZ133, MSP430F1232 Microcontroller Errata | H (2021-05-11) | 13 |

- Found through each part's product page. The tables,
  section 5.3 and the revision histories were read from the PDFs; every
  advisory in these nine sheets is marked for every revision column, so no
  record has a partial revision list.
- Section 5.3 of each sheet says the device does not support reading the
  hardware revision from memory, so the maps use the package-marking
  letter: revisions H, I, J (SLAZ125 to SLAZ127), E, G, I (SLAZ128,
  SLAZ129), C, D, F, H (SLAZ131, SLAZ133) and A (SLAZ130, SLAZ132).
- TA12, TA16, TA21, TAB22, EEM20 and CPU4 reuse the SLAZ440K summaries and
  WDG2 and US15 the SLAZ363L ones, after the texts were read on SLAZ125F
  and SLAZ128H. BCL5, PORT3, RES4, BSL5, ADC22, US13 and JTAG11 are new
  summaries written from SLAZ125F, SLAZ128H and SLAZ130G; the other sheets
  of the series were checked to list the same advisory ids.
- BSL5 (the bootstrap loader may not start with RST/NMI set to NMI) uses
  the peripheral class rom, as the other BSL advisories; RES4 (reset
  pull-down limits) uses power.
- Every revision history ends "Changes from May 29, 2018 to May 11, 2021",
  so 2021-05-11 is used.

### MSP430F13x, F14x, F14x1 (SLAZ134 to SLAZ141)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ134, MSP430F133 Microcontroller Errata | J (2021-05-11) | 33 |
| SLAZ135, MSP430F135 Microcontroller Errata | J (2021-05-11) | 33 |
| SLAZ136, MSP430F147 Microcontroller Errata | J (2021-05-11) | 34 |
| SLAZ137, MSP430F1471 Microcontroller Errata | J (2021-05-11) | 25 |
| SLAZ138, MSP430F148 Microcontroller Errata | J (2021-05-11) | 34 |
| SLAZ139, MSP430F1481 Microcontroller Errata | J (2021-05-11) | 25 |
| SLAZ140, MSP430F149 Microcontroller Errata | J (2021-05-11) | 34 |
| SLAZ141, MSP430F1491 Microcontroller Errata | J (2021-05-11) | 25 |

- Found through each part's product page (or the search result that gave
  the sheet). The tables, section 5.3, the revision histories and the
  advisory texts were read from the PDFs; every sheet's revision history
  ends "Changes from October 9, 2019 to May 11, 2021", so 2021-05-11 is
  used.
- Section 5.3 says the devices do not support reading the hardware
  revision from memory, so the maps use the package-marking letter. The
  tables have ten revision columns: AE, AD, AB, AA, S, Q, O, N, M and L.
- ADC11 (ADC12 leakage after a conversion) has a single mark in the five
  sheets with an ADC12. Neither the PDF text nor TI's HTML version, as read
  here, shows which column it is in; the column (L) was taken from the CI
  table check (source_tables.py), which places marks by their position in
  `pdftotext -layout` output. Every other advisory is marked for all ten
  revisions. The MSP430F1471, F1481 and F1491 sheets list no ADC
  advisories.
- TA12, TA16, TA21, TAB22, EEM20 and CPU4 reuse the SLAZ440K summaries;
  ADC18, ADC25, TB2, TB16, TB24, US14, US15 and WDG2 the SLAZ363L ones;
  MPY2 the SLAZ354J one; BCL5, PORT3, RES4, BSL5 and US13 the SLAZ125F and
  SLAZ128H ones. ADC1, ADC5, ADC7 to ADC11, RES3, TB1, TB3, TB4, TB14, BSL3
  and BSL4 are new summaries written from SLAZ135J and SLAZ136J.
- The revision names AA, AB, AD and AE are kept as printed on the package;
  the revision map schema was widened to take two upper-case letters for
  them (SCHEMA_PROPOSALS.md P24).

### MSP430F15x, F16x, F161x (SLAZ142 to SLAZ150)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ142, MSP430F155 Microcontroller Errata | I (2021-05-11) | 26 |
| SLAZ143, MSP430F156 Microcontroller Errata | I (2021-05-11) | 26 |
| SLAZ144, MSP430F157 Microcontroller Errata | I (2021-05-11) | 26 |
| SLAZ145, MSP430F1610 Microcontroller Errata | I (2021-05-17) | 27 |
| SLAZ146, MSP430F1611 Microcontroller Errata | I (2021-05-17) | 27 |
| SLAZ147, MSP430F1612 Microcontroller Errata | I (2021-05-17) | 27 |
| SLAZ148, MSP430F167 Microcontroller Errata | I (2021-05-11) | 26 |
| SLAZ149, MSP430F168 Microcontroller Errata | I (2021-05-11) | 26 |
| SLAZ150, MSP430F169 Microcontroller Errata | I (2021-05-11) | 26 |

- Found through each part's product page (or the search result that gave
  the sheet). The tables, section 5.3 and the revision histories were read
  from the PDFs, and for SLAZ142, SLAZ143, SLAZ145 and SLAZ146 also from
  TI's HTML version, where each mark is in its own table cell.
- The PDF text does not show the column of a partial row. The HTML tables
  mark DAC4 and US14 for revisions B and C and XOSC4 for revision B only
  (SLAZ142, SLAZ143), and DAC4 and US14 for revision A only (SLAZ145,
  SLAZ146). SLAZ144, SLAZ148, SLAZ149, SLAZ150 and SLAZ147 have the same
  advisories with the same mark counts and were given the same columns;
  the CI table check (source_tables.py) compares every sheet with its PDF.
- Section 5.3 of each sheet says the device does not support reading the
  hardware revision from memory, so the maps use the package-marking
  letter: revisions B to E (F15x, F16x) and A, B (F161x).
- TA12, TA16, TA21, TAB22 and CPU4 reuse the SLAZ440K summaries; ADC18,
  ADC25, DAC4, TB2, TB16, TB24, US14, US15 and WDG2 the SLAZ363L ones; MPY2
  the SLAZ354J one and BCL5 the SLAZ125F one. I2C7 to I2C16 (the USART's
  I2C mode), XOSC4 and CPU41 are new summaries written from SLAZ142I and
  SLAZ145I.
- Revision histories: the F15x and F16x sheets and SLAZ147 end "Changes
  from October 9, 2019 to May 11, 2021" (SLAZ147: "... to May 17, 2021");
  SLAZ145 and SLAZ146 end "Changes from May 12, 2021 to May 17, 2021".

### MSP430F677x, MSP430F676x and MSP430F67791 (parts without the A suffix)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ350, MSP430F6779 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ475, MSP430F6778 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ476, MSP430F6777 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ477, MSP430F6776 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ478, MSP430F6775 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ479, MSP430F6769 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ481, MSP430F6767 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ482, MSP430F6766 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ483, MSP430F6765 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ514, MSP430F67791 Microcontroller Errata | AC (2021-05-19) | 45 |

- Found through web searches that returned each sheet's page in TI's
  document viewer. The section 1 table was read from the HTML viewer and
  the section 2 to 4 tables, the TLV table (section 5.3) and the revision
  history from each PDF, with five sample advisory texts per sheet (DMA9,
  SD3, AUXPMM1 or AUXPMM2, RTC8 or PORT26, USCI50).
- Every sheet lists one silicon revision, A (TLV hardware revision 10h),
  and every revision history is "Changes from April 24, 2019 to May 19,
  2021", so 2021-05-19 is used.
- The tables are the SLAZ597V (MSP430F6779A) advisories plus AUXPMM1 and
  RTC8; SLAZ514 (MSP430F67791) also lacks AES1. The records reuse the
  SLAZ597V summaries. AUXPMM1 (no switch back to DVCC after an auxiliary
  supply sagged below the SVSH POR level) and RTC8 (no correct tamper time
  stamp with DVCC and AUXVCC1 off) are new summaries of the SLAZ350AD
  text, which the other sheets' texts match.
- SLAZ480 (MSP430F6768) is in the next section.

### MSP430F6768, MSP430F674x and four MSP430F67xx1 parts

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ480, MSP430F6768 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ484, MSP430F6749 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ485, MSP430F6748 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ486, MSP430F6747 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ487, MSP430F6746 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ488, MSP430F6745 Microcontroller Errata | AD (2021-05-19) | 46 |
| SLAZ502, MSP430F67471 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ503, MSP430F67481 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ506, MSP430F67661 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ508, MSP430F67681 Microcontroller Errata | AC (2021-05-19) | 45 |

- SLAZ480 and SLAZ485 were found through the errata links in the
  MSP430F677x/F676x/F674x datasheet's documentation support section in TI's
  document viewer, the others through web searches. The section 1 table
  was read from each sheet's HTML viewer page and the section 1 to 4
  tables, the TLV table and the revision history from each PDF, with four
  sample advisory texts per sheet (DMA9, AUXPMM1, RTC8, USCI50).
- The MSP430F6768 and MSP430F674x sheets carry exactly the SLAZ350AD table
  (46 advisories) and the MSP430F67xx1 sheets exactly the SLAZ514AC table
  (45, no AES1), all for revision A only (TLV 10h). The records reuse the
  SLAZ350AD summaries. Every revision history is "Changes from April 24,
  2019 to May 19, 2021", so 2021-05-19 is used.

### The other ten MSP430F67xx1 parts (SLAZ500 to SLAZ513)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ500, MSP430F67451 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ501, MSP430F67461 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ504, MSP430F67491 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ505, MSP430F67651 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ507, MSP430F67671 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ509, MSP430F67691 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ510, MSP430F67751 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ511, MSP430F67761 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ512, MSP430F67771 Microcontroller Errata | AC (2021-05-19) | 45 |
| SLAZ513, MSP430F67781 Microcontroller Errata | AC (2021-05-19) | 45 |

- SLAZ500, SLAZ501, SLAZ505, SLAZ507 and SLAZ512 were found through the
  errata links in the MSP430F67xx1 datasheet's documentation support
  section in TI's document viewer, the others through web searches.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table and the revision history were read from each PDF, with four
  sample advisory texts per sheet (DMA9, AUXPMM1, RTC8, USCI50); SLAZ510
  and SLAZ511 were also read in the HTML viewer. With one column, the PDF
  text cannot lose a mark's position.
- Every sheet carries exactly the SLAZ514AC table (45 advisories, no
  AES1) for revision A only (TLV 10h), and the records reuse the SLAZ350AD
  summaries. Every revision history is "Changes from April 24, 2019 to
  May 19, 2021", so 2021-05-19 is used.

### MSP430F674xA and F674x1A (SLAZ569 to SLAZ578)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ569, MSP430F6745A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ570, MSP430F67451A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ571, MSP430F6746A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ572, MSP430F67461A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ573, MSP430F6747A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ574, MSP430F67471A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ575, MSP430F6748A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ576, MSP430F67481A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ577, MSP430F6749A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ578, MSP430F67491A Microcontroller Errata | V (2021-05-19) | 43 |

- Found through the errata links in the documentation support section of
  the MSP430F677xA and MSP430F67xx1A datasheets in TI's document viewer.
- Section 1 was read from TI's HTML viewer, sections 2 to 4, the TLV table
  (Rev B = 10h, Rev C = 12h) and the revision history from the PDF. Every
  sheet is revision V with the history "Changes from April 24, 2019 to May
  19, 2021", so 2021-05-19 is used.
- Each table is the SLAZ597V (MSP430F6779A) table: 44 advisories, 43 for
  the parts ending in 1A (no AES1). DMA9 marks revision B only in the
  HTML tables; a PDF text extraction shows its single mark under
  revision C, so the HTML is followed (as for SLAZ597) and the CI table
  check reads the PDF. The records reuse the SLAZ597V summaries.

### MSP430F676xA and F676x1A (SLAZ579 to SLAZ588)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ579, MSP430F6765A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ580, MSP430F67651A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ581, MSP430F6766A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ582, MSP430F67661A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ583, MSP430F6767A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ584, MSP430F67671A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ585, MSP430F6768A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ586, MSP430F67681A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ587, MSP430F6769A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ588, MSP430F67691A Microcontroller Errata | V (2021-05-19) | 43 |

- Found through the errata links in the documentation support section of
  the MSP430F677xA and MSP430F67xx1A datasheets in TI's document viewer.
- Section 1 was read from TI's HTML viewer, sections 2 to 4, the TLV table
  (Rev B = 10h, Rev C = 12h) and the revision history from the PDF. Every
  sheet is revision V with the history "Changes from April 24, 2019 to May
  19, 2021", so 2021-05-19 is used.
- Each table is the SLAZ597V (MSP430F6779A) table: 44 advisories, 43 for
  the parts ending in 1A (no AES1). DMA9 marks revision B only in the
  HTML tables; a PDF text extraction shows its single mark under
  revision C, so the HTML is followed (as for SLAZ597) and the CI table
  check reads the PDF. The records reuse the SLAZ597V summaries.

### MSP430F677xA and F677x1A (SLAZ589 to SLAZ596, SLAZ598)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ589, MSP430F6775A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ590, MSP430F67751A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ591, MSP430F6776A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ592, MSP430F67761A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ593, MSP430F6777A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ594, MSP430F67771A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ595, MSP430F6778A Microcontroller Errata | V (2021-05-19) | 44 |
| SLAZ596, MSP430F67781A Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ598, MSP430F67791A Microcontroller Errata | V (2021-05-19) | 43 |

- Found through the errata links in the documentation support section of
  the MSP430F677xA and MSP430F67xx1A datasheets in TI's document viewer.
- Section 1 was read from TI's HTML viewer, sections 2 to 4, the TLV table
  (Rev B = 10h, Rev C = 12h) and the revision history from the PDF. Every
  sheet is revision V with the history "Changes from April 24, 2019 to May
  19, 2021", so 2021-05-19 is used.
- Each table is the SLAZ597V (MSP430F6779A) table: 44 advisories, 43 for
  the parts ending in 1A (no AES1). DMA9 marks revision B only in the
  HTML tables; a PDF text extraction shows its single mark under
  revision C, so the HTML is followed (as for SLAZ597) and the CI table
  check reads the PDF. The records reuse the SLAZ597V summaries.

### MSP430F672x and F673x (SLAZ338 to SLAZ347)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ338, MSP430F6720 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ339, MSP430F6721 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ340, MSP430F6723 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ341, MSP430F6724 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ342, MSP430F6725 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ343, MSP430F6726 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ344, MSP430F6730 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ345, MSP430F6731 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ346, MSP430F6733 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ347, MSP430F6734 Microcontroller Errata | AF (2021-05-19) | 43 |

- Found through the errata links in the documentation support section of
  the MSP430F673x/F672x datasheet in TI's document viewer.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table (Rev A = 10h) and the revision history ("Changes from
  April 24, 2019 to May 19, 2021") were read from each PDF. With one
  column, the PDF text cannot lose a mark's position.
- Every sheet lists the same 43 advisories. The records reuse the SLAZ350AD
  summaries; LCDB5 reuses SLAZ327AC and PMM7 and EEM8 reuse SLAZ279AA. The
  PMM7, LCDB5, EEM8 and AUXPMM1 texts were compared in SLAZ349AF
  (MSP430F6736, same series, also read in the HTML viewer), which matches
  these sheets' tables.

### MSP430F6735, F6736, F67621 and F67641 (SLAZ348, SLAZ349, SLAZ606, SLAZ607)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ348, MSP430F6735 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ349, MSP430F6736 Microcontroller Errata | AF (2021-05-19) | 43 |
| SLAZ606, MSP430F67641 Microcontroller Errata | V (2021-05-19) | 43 |
| SLAZ607, MSP430F67621 Microcontroller Errata | V (2021-05-19) | 43 |

- SLAZ348 and SLAZ349 were found through the errata links in the
  documentation support section of the MSP430F673x/F672x datasheet in TI's
  document viewer, SLAZ606 and SLAZ607 through a web search and the
  MSP430F67641 datasheet.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table (Rev A = 10h) and the revision history ("Changes from
  April 24, 2019 to May 19, 2021") were read from each PDF; SLAZ349 was
  also read in the HTML viewer. With one column, the PDF text cannot lose
  a mark's position.
- All four list the 43 advisories of SLAZ338 to SLAZ347 and reuse the same
  summaries; the SLAZ349AF texts of PMM7, LCDB5, EEM8 and AUXPMM1 were
  compared with them. SLAZ606 and SLAZ607 are revision V (first edition
  August 2014).

### MSP430F673xA (SLAZ646 to SLAZ651)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ646, MSP430F6736A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ647, MSP430F6735A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ648, MSP430F6734A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ649, MSP430F6733A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ650, MSP430F6731A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ651, MSP430F6730A Microcontroller Errata | S (2021-05-11) | 42 |

- Found through the errata links in the documentation support section of
  the MSP430F673xA/F672xA datasheet in TI's document viewer.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table (Rev B = 11h) and the revision history ("Changes from
  April 24, 2019 to May 11, 2021", so 2021-05-11) were read from each PDF;
  SLAZ646 was also read in the HTML viewer.
- Every sheet lists the same 42 advisories (the MSP430F672x/F673x list
  without AUXPMM1) and reuses the same summaries; the SLAZ646S texts of
  PMM7, PMM11, PMM12, PORT15 and DMA9 were compared with them.

### MSP430F665x, F645x, F565x and F535x (SLAZ337, SLAZ490 to SLAZ496)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ337, MSP430F6659 Microcontroller Errata | AA (2021-09-02) | 43 |
| SLAZ490, MSP430F6658 Microcontroller Errata | AA (2021-09-02) | 43 |
| SLAZ491, MSP430F6459 Microcontroller Errata | AB (2021-09-02) | 41 |
| SLAZ492, MSP430F6458 Microcontroller Errata | AB (2021-09-02) | 41 |
| SLAZ493, MSP430F5659 Microcontroller Errata | AA (2021-09-02) | 41 |
| SLAZ494, MSP430F5658 Microcontroller Errata | AA (2021-09-02) | 41 |
| SLAZ495, MSP430F5359 Microcontroller Errata | AB (2021-09-02) | 39 |
| SLAZ496, MSP430F5358 Microcontroller Errata | AB (2021-09-02) | 39 |

- Found through the errata links in the documentation support section of
  the MSP430F665x/F645x/F565x/F535x datasheet in TI's document viewer.
- The section 1 and section 3 tables were read from TI's HTML viewer, the
  section 2 and 4 tables, the TLV table and the revision history from the
  PDF. The PDF text does not show the column of a single mark: for
  SLAZ337 and SLAZ494 the text extraction put EEM16 under Rev B, while
  every HTML table marks it for Rev A only; the HTML is followed and the
  CI table check reads the PDF tables.
- The tables print Rev B before Rev A. Rev A reads TLV 10h and Rev B 11h,
  so A is the earlier silicon and the maps list A first. ADC25, EEM16 and
  USB11 mark Rev A only, so their fixed revision is B.
- SLAZ337's history is "Changes from May 11, 2021 to September 2, 2021",
  the others' "Changes from August 27, 2021 to September 2, 2021" (TB25
  added), so 2021-09-02 is used for all eight.
- The records reuse the SLAZ336AD (MSP430F6638) summaries, and SLAZ597V
  for PORT26 and BSL14; the SLAZ337AA texts of PORT26, USB11, TB25,
  ADC25, RTC16 and BSL14 were compared with them.
- TI's document viewer also names MSP430F6459-HIREL in SLAZ491's page
  data, but the PDF title names only the MSP430F6459, so the records list
  only that part.

### MSP430F672xA (SLAZ652 to SLAZ657)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ652, MSP430F6726A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ653, MSP430F6725A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ654, MSP430F6724A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ655, MSP430F6723A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ656, MSP430F6721A Microcontroller Errata | S (2021-05-11) | 42 |
| SLAZ657, MSP430F6720A Microcontroller Errata | S (2021-05-11) | 42 |

- Found through the errata links in the documentation support section of
  the MSP430F673xA/F672xA datasheet in TI's document viewer.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table (Rev B = 11h) and the revision history ("Changes from
  April 24, 2019 to May 11, 2021", so 2021-05-11) were read from each PDF;
  SLAZ646 was also read in the HTML viewer.
- Every sheet lists the same 42 advisories (the MSP430F672x/F673x list
  without AUXPMM1) and reuses the same summaries; the SLAZ646S texts of
  PMM7, PMM11, PMM12, PORT15 and DMA9 were compared with them.

### MSP430F6433, F6435 and F6436 (SLAZ324 to SLAZ326)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ324, MSP430F6433 Microcontroller Errata | AC (2021-05-19) | 50 |
| SLAZ325, MSP430F6435 Microcontroller Errata | AC (2021-05-19) | 50 |
| SLAZ326, MSP430F6436 Microcontroller Errata | AC (2021-09-02) | 52 |

- Found through the errata links on TI's MSP430F6433, MSP430F6435 and
  MSP430F6436 product pages.
- TI's document viewer serves the PDF for these sheets, so the tables, the
  TLV table (Rev D = 22h, Rev E = 23h) and the revision history were read
  from the PDF. As in SLAZ327AC, every row has two check marks except
  ADC25, BSL6 and BSL7, whose single mark is taken as D, as in SLAZ327 and
  the HTML tables of SLAZ320AC, SLAZ322AD and SLAZ447AB; the CI table check
  reads the PDF tables.
- SLAZ326AC (history "Changes from August 27, 2021 to September 2, 2021",
  TB25 added) lists exactly the SLAZ327AC advisories. SLAZ324AC and
  SLAZ325AC (history "Changes from April 24, 2019 to May 19, 2021") lack
  DAC5 and TB25. All records reuse the SLAZ327AC summaries.

### MSP430F51x1 and F51x2 (SLAZ246 to SLAZ251)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ246, MSP430F5131 Microcontroller Errata | Z (2021-05-11) | 38 |
| SLAZ247, MSP430F5132 Microcontroller Errata | Z (2021-05-11) | 41 |
| SLAZ248, MSP430F5151 Microcontroller Errata | Z (2021-05-11) | 38 |
| SLAZ249, MSP430F5152 Microcontroller Errata | Z (2021-05-11) | 41 |
| SLAZ250, MSP430F5171 Microcontroller Errata | Z (2021-05-11) | 38 |
| SLAZ251, MSP430F5172 Microcontroller Errata | Z (2021-05-11) | 41 |

- Found through the errata links in the documentation support section of
  the MSP430F51x2/F51x1 datasheet in TI's document viewer.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table (Rev C = 30h) and the revision history ("Changes from
  February 20, 2020 to May 11, 2021", so 2021-05-11) were read from each
  PDF; the SLAZ251 section 1 table was also read in the HTML viewer.
- The F51x2 parts (with ADC10_A) list 41 advisories; the F51x1 parts the
  same without ADC39, ADC42 and ADC69.
- The records reuse the SLAZ301AD (MSP430F5510) summaries, and SLAZ336AD
  for PMM26; the SLAZ249Z texts of ADC39, ADC42, ADC69, SYS12, PMAP1 and
  PMM26 were compared with them.
- New summaries, read from SLAZ251Z: PORT21 (PxSEL on XIN does not turn
  off the port function of XOUT; peripheral `gpio`), TD1 (Timer_D counter
  not writable right after a halt that follows an external clear) and TD2
  (Timer_D up/down mode fails in high-resolution mode, no workaround); the
  Timer_D advisories use peripheral `timer` and the tag `timer_d`.

### MSP430F521x and F522x (SLAZ252 to SLAZ263)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ252, MSP430F5212 Microcontroller Errata | AB (2021-08-27) | 40 |
| SLAZ254, MSP430F5214 Microcontroller Errata | AB (2021-08-27) | 40 |
| SLAZ255, MSP430F5217 Microcontroller Errata | AB (2021-08-27) | 40 |
| SLAZ257, MSP430F5219 Microcontroller Errata | AB (2021-08-27) | 40 |
| SLAZ258, MSP430F5222 Microcontroller Errata | AB (2021-08-27) | 43 |
| SLAZ260, MSP430F5224 Microcontroller Errata | AB (2021-08-27) | 43 |
| SLAZ261, MSP430F5227 Microcontroller Errata | AB (2021-08-27) | 43 |
| SLAZ263, MSP430F5229 Microcontroller Errata | AB (2021-08-27) | 43 |

- Found through the errata links in the documentation support section of
  the MSP430F522x/F521x datasheet in TI's document viewer.
- The section 1 to 4 tables (a single revision column, every row marked),
  the TLV table (Rev B = 11h) and the revision history were read from each
  PDF; the SLAZ263 section 1 table was also read in the HTML viewer. The
  histories read "Changes from July 14, 2021 to August 27, 2021" (SLAZ263:
  from May 11, 2021), with TB25 added, so 2021-08-27 is used.
- The F522x parts (with ADC10_A) list 43 advisories; the F521x parts the
  same without ADC39, ADC42 and ADC69.
- The records reuse the SLAZ548T (MSP430F5249) summaries, and SLAZ336AD
  for TB25; the SLAZ263AB texts of TB25 and PORT33 were compared with them.
- New summary: BSL11 (the BSL drives P1.0 high as an output when invoked;
  peripheral `rom`, as BSL7), read from SLAZ263AB.

### MSP430FR5969 family (FR5969, FR5947, FR59471, FR5948, FR5949, FR5957, FR5959)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ473, MSP430FR5969 Microcontroller Errata (also MSP430FR5969-SP) | AG (2021-08-27) | 47 |
| SLAZ463, MSP430FR5947 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ464, MSP430FR5948 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ465, MSP430FR5949 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ467, MSP430FR5957 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ469, MSP430FR5959 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ602, MSP430FR59471 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ468, MSP430FR5958 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ471, MSP430FR5967 Microcontroller Errata | Z (2021-08-27) | 47 |
| SLAZ472, MSP430FR5968 Microcontroller Errata | Z (2021-08-27) | 47 |

- The sheets were found through TI's product pages for each part, which the
  MSP-TS430RGZ48C target board page links to. Each sheet's four tables, TLV
  table (F 30h, G 31h, H 40h) and revision history were read from the HTML
  viewer, and the advisory list and a sample of advisory texts (ADC67's lot
  trace code limit of 88XXXXX among them) from the PDF. They match SLAZ601Z
  row for row (PMM24 marks G and F only), so the records reuse the SLAZ601Z
  summaries.
- TI's product pages date these sheets October 21, 2021, but every sheet's
  own revision history ends "Changes from ... to August 27, 2021"; the
  records use 2021-08-27.
- AES1 is reworded in SLAZ601 and SLAZ597 as well: the advisory's title says
  an ongoing AES operation cannot be aborted by writing AESAXIN, while its
  description says such a write aborts it or sets AESERRFG. The summary now
  says only that the write is not a reliable way to abort and the result
  cannot be relied on, which both readings support.
- The MSP430FR5958, MSP430FR5967 and MSP430FR5968 sheets (SLAZ468Z,
  SLAZ471Z, SLAZ472Z) were added later, found through web searches that
  returned their HTML versions. Their four tables, TLV table and revision
  history were read from the HTML viewer, with the ADC67 text (lot trace
  code limit 88XXXXX). They match SLAZ601Z row for row and reuse its
  summaries.

### MSP430FR6989 and MSP430FR584x/FR585x/FR586x

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ517, MSP430FR6989 Microcontroller Errata | AG (2021-08-27) | 47 |
| SLAZ451, MSP430FR5847 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ452, MSP430FR5848 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ453, MSP430FR5849 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ456, MSP430FR5858 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ457, MSP430FR5859 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ460, MSP430FR5868 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ461, MSP430FR5869 Microcontroller Errata | Z (2021-08-27) | 46 |

- Found through the product pages linked from the MSP-TS430RGZ48C page
  (SLAZ517 also from the MSP430FR6989 page itself). Tables, TLV values and
  revision histories come from the HTML viewer, advisory lists and sample
  texts from each PDF.
- The FR58xx sheets list the SLAZ601Z advisories without AES1, with the same
  revisions (F, G, H = TLV 30h, 31h, 40h) and marks, and reuse its
  summaries.
- SLAZ517 has revisions C (21h), D (22h) and E (30h). It lacks ADC41, ADC67,
  CS3, DMA11, PMM33, WDG5 and EEM23 and adds ESI2, PMM21, PMM27, PMM29,
  RTC12, TA22 and EEM29. PMM24 and EEM29 mark revision C only (fixed in D)
  and PMM27 C and D (fixed in E). RTC12 reuses the SLAZ681O summary and the
  rest of the shared advisories the SLAZ601Z ones, after comparing the
  texts. New summaries: ESI2 (Extended Scan Interface, filed under the
  peripheral class adc, as the closest one), PMM21, PMM27, PMM29, TA22 and
  EEM29.
- The MSP430FR6889 sheet (SLAZ521AA) was added later, found through a web
  search that returned its HTML version; it is listed with SLAZ522 below.

### MSP430FR6988, FR69891, FR5988 and FR6987 (SLAZ518, SLAZ519, SLAZ524, SLAZ623)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ518, MSP430FR6988 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ519, MSP430FR69891 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ524, MSP430FR5988 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ623, MSP430FR6987 Microcontroller Errata | AA (2021-08-27) | 47 |

- Found through web searches that returned each sheet's HTML version.
  SLAZ518, SLAZ519 and SLAZ524 were read entirely from the HTML viewer
  (all four tables, TLV table and revision history). For SLAZ623 the
  section 1 and 3 tables come from the HTML viewer and the section 2 and 4
  tables, TLV table, revision history and GC4 text from the PDF.
- All four carry exactly the SLAZ517AG tables (47 advisories, revisions C,
  D, E = TLV 21h, 22h, 30h; PMM24 and EEM29 on C only, PMM27 on C and D;
  empty preprogrammed-software table), so the records reuse the SLAZ517AG
  summaries. The GC4 text on SLAZ623 refers to GC1, as on SLAZ517.
- Revision histories end "Changes from July 14, 2021 to August 27, 2021",
  so 2021-08-27 is used.

### MSP430FR6877, FR68791, FR6977, FR6979, FR6972, FR6970, FR6872 (SLAZ613 to SLAZ633)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ613, MSP430FR6877 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ615, MSP430FR68791 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ620, MSP430FR6977 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ621, MSP430FR6979 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ627, MSP430FR6972 Microcontroller Errata | W (2021-08-27) | 42 |
| SLAZ628, MSP430FR6872 Device Erratasheet | S (2019-09) | 38 |
| SLAZ633, MSP430FR6970 Device Erratasheet | S (2019-09) | 39 |

- Found through web searches (SLAZ613, SLAZ615, SLAZ627, SLAZ628) and the
  MSP430FR6977, MSP430FR6979 and MSP430FR6970 product pages.
- SLAZ613AA and SLAZ620AA were read entirely from the HTML viewer. For
  SLAZ615AA and SLAZ621AA the section 1 and 3 tables come from the HTML
  viewer and the section 2 and 4 tables, TLV table, revision history and
  GC4 text from the PDF. SLAZ613 and SLAZ615 carry exactly the SLAZ522AA
  table (46 advisories, no AES1) and SLAZ620 and SLAZ621 exactly the
  SLAZ517AG table (47), revisions C, D, E (TLV 21h, 22h, 30h); the records
  reuse those summaries. Revision histories end "Changes from July 14,
  2021 to August 27, 2021".
- SLAZ627W (MSP430FR6972) has two revisions, A (TLV 10h) and B (20h): 42
  advisories, all on both except PMM24 and PMM27 (A only, fixed in B). Its
  tables, TLV table and revision history ("Changes from May 17, 2021 to
  August 27, 2021") were read from the HTML viewer, and the ADC67, GC4,
  PMM24, PMM27, RTC12, PORT28, CS7, ADC70, TB25, DMA7 and USCI45 texts
  from the PDF. The records reuse the SLAZ602Z summaries (PMM27 and RTC12
  the SLAZ517AG ones); GC4 reuses the SLAZ664S record because this sheet
  does not list GC1 and its GC4 workaround does not mention it. ADC67
  names the lot trace code limit 88XXXXX, as in SLAZ602Z.
- SLAZ633S (MSP430FR6970) and SLAZ628S (MSP430FR6872) are titled "Device
  Erratasheet", were last revised in September 2019 and exist only as PDF
  (the product pages date them Oct 9, 2019). Their revision history gives
  no dates, so `2019-09` from the cover is used. They carry the SLAZ627W
  table without ADC70, ADC71 and TB25 (added to SLAZ627 in 2021), and
  SLAZ628 also without AES1. Same revisions and TLV values.
- The 2019 sheets use an older layout: the tables are headed "1 Functional
  Errata Revision History" to "4 Fixed by Compiler Errata Revision History",
  section 5 is "Package Markings" and the TLV structure is section 6, so the
  revision maps cite section 6. `ti_table.py` accepts these headings as the
  start and end of the advisory tables, so the Cross-check reads them too.
- In SLAZ633S and SLAZ628S, PMM24 and PMM27 carry one check mark each and
  the PDF text read through the web does not show which column (Rev B or
  Rev A) it sits in. The Cross-check, which reads the PDF's layout text
  and places each mark by its position, puts both under Rev A, as the
  SLAZ627W HTML table does; the records give revision A and carry no
  unverified marks (they were marked unverified in the first version of
  these files, before `ti_table.py` could read these sheets).
- SLAZ633 and SLAZ628 reuse the 2021 summaries of SLAZ602Z and SLAZ517AG
  and the SLAZ664S GC4 record. Only the ADC67 (88XXXXX) and GC4 texts of
  the 2019 sheets were compared, so a later TI wording change in another
  advisory may show in the summary but not in the sheet.

### MSP430FR6879, FR5887, FR6888, FR6927, FR6928, FR69791, FR5989, FR59891, FR5986, FR5987

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ614, MSP430FR6879 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ624, MSP430FR5887 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ617, MSP430FR6927 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ619, MSP430FR6928 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ622, MSP430FR69791 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ523, MSP430FR5989 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ525, MSP430FR59891 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ611, MSP430FR5986 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ612, MSP430FR5987 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ531, MSP430FR6888 Microcontroller Errata | AA (2021-08-27) | 46 |

- Found through the product pages (SLAZ614, SLAZ624, SLAZ617, SLAZ619,
  SLAZ622, SLAZ523, SLAZ525, SLAZ611, SLAZ531) and a web search that
  returned the HTML version of SLAZ612. The errata lists in the
  MSP430FR6989 and MSP430FR5870 datasheets name SLAZ624 as the
  MSP430FR5987 sheet; the SLAZ624 cover and its product page say
  MSP430FR5887, and SLAZ612 is the MSP430FR5987 sheet.
- The section 1 and 3 tables come from the HTML viewer and the section 2
  and 4 tables, TLV table, revision history and GC4 text from the PDF;
  SLAZ612 and SLAZ531 were read entirely from the HTML viewer. All
  revision histories end "Changes from July 14, 2021 to August 27, 2021".
- SLAZ614, SLAZ624 and SLAZ531 carry exactly the SLAZ522AA table (46
  advisories, no AES1), the others exactly the SLAZ517AG table (47),
  revisions C, D, E (TLV 21h, 22h, 30h). The records reuse those
  summaries.
- The SLAZ523 HTML version is titled for the MSP430FR5989 and
  MSP430FR5989-EP, the PDF for the MSP430FR5989 only; the records name the
  MSP430FR5989.

### MSP430FR68891, FR69271, FR5972, FR6922, FR59721, FR5922, FR5970, FR5872, FR58721, FR5870

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ616, MSP430FR68891 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ618, MSP430FR69271 Microcontroller Errata | AA (2021-08-27) | 47 |
| SLAZ631, MSP430FR5972 Microcontroller Errata | U (2021-08-27) | 42 |
| SLAZ629, MSP430FR6922 Microcontroller Errata | U (2021-08-27) | 42 |
| SLAZ643, MSP430FR59721 Microcontroller Errata | U (2021-08-27) | 42 |
| SLAZ665, MSP430FR5922 Microcontroller Errata | U (2021-08-27) | 42 |
| SLAZ637, MSP430FR5970 Microcontroller Errata | U (2021-08-27) | 42 |
| SLAZ632, MSP430FR5872 Microcontroller Errata | U (2021-08-27) | 41 |
| SLAZ644, MSP430FR58721 Microcontroller Errata | U (2021-08-27) | 41 |
| SLAZ638, MSP430FR5870 Microcontroller Errata | U (2021-08-27) | 41 |

- Found through the product pages (SLAZ618, SLAZ631, SLAZ632, SLAZ644),
  the errata list in the MSP430FR5870 datasheet (SLAZ643, SLAZ665,
  SLAZ637, SLAZ638) and web searches (SLAZ616, SLAZ629). That datasheet
  names SLAZ627 as the MSP430FR5972 sheet; the MSP430FR5972 product page
  gives SLAZ631, and SLAZ627 is the MSP430FR6972 sheet.
- SLAZ616AA and SLAZ618AA were read entirely from the HTML viewer. They
  carry exactly the SLAZ522AA (46) and SLAZ517AG (47) tables, revisions
  C, D, E (TLV 21h, 22h, 30h), and the records reuse those summaries.
- The eight Rev U sheets exist only as PDF. Their tables, TLV values
  (A 10h, B 20h), revision histories ("Changes from July 14, 2021 to
  August 27, 2021") and ADC67 and GC4 texts were read from the PDF.
  SLAZ631, SLAZ629, SLAZ643, SLAZ665 and SLAZ637 carry exactly the
  SLAZ627W table (42); SLAZ632, SLAZ644 and SLAZ638 the same table
  without AES1 (41, `TABLE_SLAZ632` in the tests). The records reuse the
  SLAZ627W summaries.
- In these PDFs PMM24 and PMM27 carry one check mark each, and the PDF
  text read through the web does not show its column. The records give
  revision A, as SLAZ627W does; the Cross-check, which reads the PDF's
  layout text and places each mark by its position, must match that
  before the records are merged, so they carry no unverified marks.

### MSP430FR59221, FR69721, FR69221, FR6920, FR68721, FR6870, FR6822, FR68221, FR6820

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ666, MSP430FR59221 Microcontroller Errata | T (2021-08-27) | 42 |
| SLAZ639, MSP430FR69721 Device Erratasheet | S (2019-09) | 39 |
| SLAZ641, MSP430FR69221 Device Erratasheet | S (2019-09) | 39 |
| SLAZ635, MSP430FR6920 Device Erratasheet | S (2019-09) | 39 |
| SLAZ640, MSP430FR68721 Device Erratasheet | S (2019-09) | 38 |
| SLAZ634, MSP430FR6870 Device Erratasheet | S (2019-09) | 38 |
| SLAZ630, MSP430FR6822 Device Erratasheet | S (2019-09) | 38 |
| SLAZ642, MSP430FR68221 Device Erratasheet | S (2019-09) | 38 |
| SLAZ636, MSP430FR6820 Device Erratasheet | S (2019-09) | 38 |

- Found through the errata lists in the MSP430FR5870 datasheet (SLAZ666)
  and the MSP430FR6822 datasheet (the eight 2019 sheets).
- SLAZ666T (revised August 2021) was read from the PDF. TI's HTML viewer
  for SLAZ666 still serves an older revision (dated May 2021, without
  ADC70, ADC71 and TB25, PMM24 and PMM27 on Rev A only), so it was not
  used for the tables. The PDF carries exactly the SLAZ627W table (42).
- SLAZ639S, SLAZ641S and SLAZ635S carry exactly the SLAZ633S table (39)
  and SLAZ640S, SLAZ634S, SLAZ630S, SLAZ642S and SLAZ636S exactly the
  SLAZ628S table (38, no AES1): same revisions (A 10h, B 20h, TLV in
  section 6), last revision history entry "Revision R to Revision S"
  (GC5 workaround), ADC67 lot trace code limit 88XXXXX, no GC1. Their
  files are the SLAZ633/SLAZ628 files with the document and device
  changed, so they carry the same summaries and the same `2019-09` date.
- In all nine PDFs PMM24 and PMM27 carry one check mark each; the records
  give Rev A, and the Cross-check (which places each mark by its position
  in the PDF's layout text) must match that before merging.

### MSP430FR2353, FR2155, FR2153, FR2433, FR2311, FR2111, FR4133

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ696, MSP430FR2353 Microcontroller Errata | H (2021-08-27) | 13 |
| SLAZ722, MSP430FR2155 Microcontroller Errata | H (2021-08-27) | 13 |
| SLAZ723, MSP430FR2153 Microcontroller Errata | H (2021-08-27) | 13 |
| SLAZ664, MSP430FR2433 Microcontroller Errata | S (2021-05-19) | 18 |
| SLAZ679, MSP430FR2311 Microcontroller Errata | R (2021-08-27) | 16 |
| SLAZ687, MSP430FR2111 Microcontroller Errata | Q (2021-08-27) | 15 |
| SLAZ550, MSP430FR4133 Microcontroller Errata | AA (2021-05-11) | 24 |

- Found through each part's product page or a web search that returned the
  sheet. The tables, advisory texts, TLV tables and revision histories were
  read from the PDFs; TI's document viewer served SLAZ679, SLAZ687 and
  SLAZ550 tables without their check marks.
- SLAZ696, SLAZ722 and SLAZ723 list the same 13 advisories as SLAZ695J, all
  for revision B (TLV 20h), and reuse its records.
- SLAZ664 (MSP430FR2433): revisions A (10h), B and C (both 11h). SLAZ679
  (MSP430FR2311): revisions A and B (both 10h). Every advisory marks all
  revisions except BSL18, which has a single mark. In the HTML viewer's
  SLAZ664 table that mark is under revision A; the text extract of the PDFs
  does not show its column, so A is also taken for SLAZ679, and the CI table
  check compares both with the PDFs. With no later revision listed, BSL18 is
  fixed in B.
- SLAZ687 (MSP430FR2111): revision B only (TLV 11h). SLAZ550
  (MSP430FR4133): revision B only (TLV 20h).
- Records reuse SLAZ695J and, for the GC, PORT28, USCI41, EEM28 and EEM30
  advisories, SLAZ601Z summaries after the texts were compared. EEM23 on
  SLAZ664, SLAZ679, SLAZ687 and SLAZ550 also reuses SLAZ601Z: their text
  lacks the clause on consecutive software breakpoints that SLAZ695J (and
  SLAZ696, SLAZ722, SLAZ723) has. New
  summaries: ADC50 and ADC63 (all four sheets with an ADC), BSL18 (SLAZ664,
  SLAZ679), CS14 (SLAZ687), CS11 and SYS23 (SLAZ550). The SLAZ550 ADC39
  record rewords the SLAZ297AC one for the ADC module (ADCSHP), and the
  SLAZ664 GC4 record drops the SLAZ601Z note on GC1, which that sheet does
  not list.
- Dates come from the revision histories: "Changes from July 14, 2021 to
  August 27, 2021" (SLAZ696, SLAZ722, SLAZ723), "Changes from May 19, 2021
  to August 27, 2021" (SLAZ679, SLAZ687), "Changes from October 9, 2019 to
  May 19, 2021" (SLAZ664) and "Changes from October 9, 2019 to May 11,
  2021" (SLAZ550).

### MSP430FR2310, FR2110, FR2100, FR2000, FR4132, FR4131

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ678, MSP430FR2310 Microcontroller Errata | R (2021-08-27) | 16 |
| SLAZ688, MSP430FR2110 Microcontroller Errata | P (2021-08-27) | 15 |
| SLAZ703, MSP430FR2100 Microcontroller Errata | M (2021-08-27) | 15 |
| SLAZ704, MSP430FR2000 Microcontroller Errata | M (2021-08-27) | 13 |
| SLAZ551, MSP430FR4132 Microcontroller Errata | W (2021-05-11) | 24 |
| SLAZ552, MSP430FR4131 Microcontroller Errata | W (2021-05-11) | 24 |

- Found through web searches that returned each sheet. The tables, TLV
  tables, revision histories and sample advisory texts were read from the
  PDFs.
- SLAZ678 (MSP430FR2310) has the SLAZ679 advisories and marks: revisions A
  and B, both TLV 10h, every advisory on both except BSL18, whose single
  mark is taken as A as on SLAZ679 (the text extract does not show its
  column; the CI table check compares it with the PDF).
- SLAZ688 (MSP430FR2110) and SLAZ703 (MSP430FR2100) list the 15 SLAZ687
  advisories, and SLAZ704 (MSP430FR2000) the same without ADC50 and ADC63,
  all for revision B only (TLV 11h). Their revision histories end "Changes
  from July 14, 2021 to August 27, 2021", so 2021-08-27 is used, while the
  page footers say "Revised October 2021".
- SLAZ551 (MSP430FR4132) and SLAZ552 (MSP430FR4131) list the 24 SLAZ550
  advisories for revision B only (TLV 20h); their revision histories end
  "Changes from October 9, 2019 to May 11, 2021".
- The records reuse the SLAZ679R, SLAZ687Q and SLAZ550AA records, including
  their EEM23 summary without the breakpoint clause, after sample texts
  (ADC50, ADC63, BSL18, CS11, CS14, SYS23, ADC39, TB25) were compared.

### MSP430FR2676, FR2675, FR2673, FR2672, FR2476, FR2475

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ724, MSP430FR2676 Microcontroller Errata | B (2021-08-27) | 9 |
| SLAZ725, MSP430FR2675 Microcontroller Errata | B (2021-08-27) | 9 |
| SLAZ735, MSP430FR2673 Microcontroller Errata | B (2021-08-27) | 9 |
| SLAZ736, MSP430FR2672 Microcontroller Errata | B (2021-08-27) | 9 |
| SLAZ726, MSP430FR2476 Microcontroller Errata | B (2021-08-27) | 9 |
| SLAZ727, MSP430FR2475 Microcontroller Errata | B (2021-08-27) | 9 |

- Found through web searches or the product pages (MSP430FR2673,
  MSP430FR2672). The tables, revision histories and sample advisory texts
  were read from the PDFs.
- Every sheet lists the same nine advisories (COMP12, CPU46, TB25, USCI42,
  USCI50, EEM23, CPU21, CPU22, CPU40) for revision A, the only one. Section
  5.3 says the devices do not support reading the hardware revision from
  memory, so the maps use the package marking.
- The records reuse the SLAZ695J summaries, except EEM23, which reuses
  SLAZ601Z because these sheets' text lacks the clause on consecutive
  software breakpoints. COMP12 (eCOMP0 output not selectable as the
  Timer0_B7 CCI1B input) is a new summary.
- The revision histories end on August 27, 2021 (SLAZ724: "Changes from May
  17, 2021 to August 27, 2021", the others "Changes from July 14, 2021 to
  August 27, 2021").

### MSP430FR2533, FR2532, FR2633, FR2632, FR2522, FR2512, FR2422

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ661, MSP430FR2533 Microcontroller Errata | T (2021-05-19) | 18 |
| SLAZ663, MSP430FR2532 Microcontroller Errata | T (2021-05-19) | 18 |
| SLAZ660, MSP430FR2633 Microcontroller Errata | S (2021-05-19) | 18 |
| SLAZ662, MSP430FR2632 Microcontroller Errata | S (2021-05-19) | 18 |
| SLAZ705, MSP430FR2522 Microcontroller Errata | H (2021-05-17) | 12 |
| SLAZ708, MSP430FR2512 Microcontroller Errata | H (2021-05-17) | 12 |
| SLAZ706, MSP430FR2422 Microcontroller Errata | H (2021-05-17) | 12 |

- Found through web searches or the product page (MSP430FR2512). The
  tables, TLV sections, revision histories and sample advisory texts
  (EEM23, GC4) were read from the PDFs, and the SLAZ661 table also from the
  HTML viewer.
- SLAZ661, SLAZ663, SLAZ660 and SLAZ662 list the 18 SLAZ664S advisories
  with the same marks: revisions A (10h), B and C (both 11h), every
  advisory on all three except BSL18, whose single mark is under revision A
  in the SLAZ661 HTML table and is taken as A on all four (the CI table
  check compares each with its PDF). Their GC4 text has no note on GC1, as
  on SLAZ664.
- SLAZ705, SLAZ708 and SLAZ706 list 12 advisories (ADC50, CPU46, CS13,
  PMM32, RTC15, USCI42, USCI47, USCI50, EEM23, CPU21, CPU22, CPU40) for
  revision A only; section 5.3 says the devices do not support reading the
  hardware revision from memory, so the maps use the package marking.
- The records reuse the SLAZ664S records, whose EEM23 text (no clause on
  consecutive software breakpoints) matches these sheets.
- Dates come from the revision histories: "Changes from October 9, 2019 to
  May 19, 2021" (SLAZ660 to SLAZ663), "Changes from April 24, 2019 to May
  17, 2021" (SLAZ705) and "Changes from May 12, 2021 to May 17, 2021"
  (SLAZ706, SLAZ708).

### MSP430G2213, G2313, G2403, G2413, G2433, G2453, G2513, G2533

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ415, MSP430G2213 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ425, MSP430G2313 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ431, MSP430G2403 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ433, MSP430G2413 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ435, MSP430G2433 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ437, MSP430G2453 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ438, MSP430G2513 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ439, MSP430G2533 Microcontroller Errata | K (2021-05-17) | 20 |

- Found through web searches that returned each sheet. The tables,
  section 5.3, the revision histories and sample advisory texts (BCL12,
  SYS15, USCI40, XOSC5 on SLAZ425) were read from the PDFs.
- Every sheet lists the same 20 advisories as SLAZ440K (MSP430G2553): 18
  functional, EEM20 debug only and CPU4 fixed by compiler, each marked for
  revisions A, B and C, so none is fixed. Section 5.3 says the devices do
  not support reading the hardware revision from memory, so the maps use
  the package marking. The records reuse the SLAZ440K summaries.
- Every revision history ends "Changes from May 12, 2021 to May 17, 2021",
  so 2021-05-17 is used. The HTML viewer titles of SLAZ437 name an
  MSP430G2453-Q1 as well; the PDF names only the MSP430G2453, so the record
  lists that part alone.

### MSP430G2153, G2203, G2233, G2253, G2303, G2333, G2353

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ409, MSP430G2153 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ412, MSP430G2203 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ419, MSP430G2233 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ421, MSP430G2253 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ423, MSP430G2303 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ427, MSP430G2333 Microcontroller Errata | K (2021-05-17) | 20 |
| SLAZ429, MSP430G2353 Microcontroller Errata | K (2021-05-17) | 20 |

- Found through web searches or the product pages (MSP430G2203,
  MSP430G2303, MSP430G2333). The tables, section 5.3 and the revision
  histories were read from the PDFs, and sample advisory texts (BCL12, TA21,
  USCI35, XOSC5) from SLAZ429.
- Every sheet lists the same 20 advisories as SLAZ440K (MSP430G2553): 18
  functional, EEM20 debug only and CPU4 fixed by compiler, each marked for
  revisions A, B and C, so none is fixed. Section 5.3 says the devices do
  not support reading the hardware revision from memory, so the maps use
  the package marking. The records reuse the SLAZ440K summaries.
- Every revision history ends "Changes from May 12, 2021 to May 17, 2021",
  so 2021-05-17 is used; the MSP430G2203, MSP430G2303 and MSP430G2333
  product pages date their sheets Jun 28, 2021.

### MSP430G2102, G2112, G2152, G2202, G2252, G2302, G2332, G2352

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ401, MSP430G2102 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ403, MSP430G2112 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ408, MSP430G2152 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ411, MSP430G2202 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ420, MSP430G2252 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ422, MSP430G2302 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ426, MSP430G2332 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ428, MSP430G2352 Microcontroller Errata | J (2021-05-17) | 12 |

- Found through web searches. The tables, section 5.3 and the revision
  histories were read from the PDFs, and the advisory texts from SLAZ422.
- Every sheet lists the same 12 advisories (BCL12, BCL14, SYS15, TA12,
  TA16, TA21, TAB22, USI4, USI5, XOSC5, EEM20 debug only, CPU4 fixed by
  compiler), each marked for revisions B and A, so none is fixed. Section
  5.3 says the devices do not support reading the hardware revision from
  memory, so the maps use the package marking.
- BCL14 (LFXT1 bypass with P2SEL.7 clear), USI4 (USI I2C slave SCL glitch)
  and USI5 (extra SCLK after a USI reset) are new summaries; the other nine
  reuse the SLAZ440K records, whose texts match.
- Every revision history ends "Changes from May 12, 2021 to May 17, 2021",
  so 2021-05-17 is used.

### MSP430G2212, G2232, G2231, G2131, G2121

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ414, MSP430G2212 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ418, MSP430G2232 Microcontroller Errata | J (2021-05-17) | 12 |
| SLAZ417, MSP430G2231 Microcontroller Errata | I (2021-05-17) | 14 |
| SLAZ406, MSP430G2131 Microcontroller Errata | I (2021-05-17) | 14 |
| SLAZ405, MSP430G2121 Microcontroller Errata | I (2021-05-17) | 14 |

- Found through web searches. The tables, section 5.3 and the revision
  histories were read from the PDFs, and the FLASH16, XOSC8 and BCL14
  texts from SLAZ417 and SLAZ406.
- SLAZ414 and SLAZ418 list the 12 SLAZ422J advisories, each marked for
  revisions B and A, and use the same records.
- SLAZ417, SLAZ406 and SLAZ405 list 14 advisories for revisions G, F, E
  and D: the 12 of SLAZ422J plus FLASH16 (INFOA write with LOCKA set hits
  main flash at 0xFC40-0xFC7F) and XOSC8 (ACLK failure with a crystal ESR
  below 40 kOhm), both new summaries. Every advisory is marked for all four
  revisions except XOSC8, which has one mark. The PDF text does not show
  its column; the SLAZ417 HTML table puts it under revision D, so the
  records give D with fixed_in_revision E, and the CI table check compares
  each sheet with its PDF. The SLAZ406 and SLAZ405 HTML tables have lost
  their marks.
- Section 5.3 of each says the device does not support reading the
  hardware revision from memory, so the maps use the package marking.
- Dates come from the revision histories, which end on May 17, 2021
  ("Changes from May 29, 2018 to May 17, 2021" on SLAZ417, "Changes from
  May 12, 2021 to May 17, 2021" on the others).

### MSP430G2001, G2101, G2111, G2201, G2211

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ399, MSP430G2001 Microcontroller Errata | H (2021-05-17) | 12 |
| SLAZ400, MSP430G2101 Microcontroller Errata | H (2021-05-17) | 12 |
| SLAZ402, MSP430G2111 Microcontroller Errata | H (2021-05-17) | 12 |
| SLAZ410, MSP430G2201 Microcontroller Errata | H (2021-05-17) | 12 |
| SLAZ413, MSP430G2211 Microcontroller Errata | H (2021-05-17) | 14 |

- Found through web searches. The tables, section 5.3 and the revision
  histories were read from the PDFs.
- SLAZ399, SLAZ400, SLAZ402 and SLAZ410 list 12 advisories (the 14 of
  SLAZ417I without USI4 and USI5); SLAZ413 lists the same 14 as SLAZ417I.
  Every advisory is marked for revisions G, F, E and D except XOSC8, which
  has one mark, taken as revision D as on SLAZ417I (the CI table check
  compares each sheet with its PDF).
- The records reuse the SLAZ440K summaries and the FLASH16, XOSC8, BCL14,
  USI4 and USI5 summaries of SLAZ417I and SLAZ422J. Section 5.3 says the
  devices do not support reading the hardware revision from memory, so
  the maps use the package marking.
- Every revision history ends "Changes from May 12, 2021 to May 17, 2021",
  so 2021-05-17 is used. The HTML title of SLAZ410 also names
  MSP430G2201-Q1, which the PDF does not; only MSP430G2201 is recorded.

### MSP430F2232, F2234, F2252, F2254, F2272, F2274 (SLAZ164 to SLAZ169)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ164, MSP430F2232 Microcontroller Errata | O (2021-05-11) | 39 |
| SLAZ165, MSP430F2234 Microcontroller Errata | O (2021-05-11) | 39 |
| SLAZ166, MSP430F2252 Microcontroller Errata | O (2021-05-11) | 39 |
| SLAZ167, MSP430F2254 Microcontroller Errata | O (2021-05-11) | 39 |
| SLAZ168, MSP430F2272 Microcontroller Errata | O (2021-05-11) | 39 |
| SLAZ169, MSP430F2274 Microcontroller Errata | O (2021-05-11) | 39 |

- Found through web searches that returned each sheet's HTML pages. The
  advisory tables (sections 1 to 4), section 5.3 and the revision histories
  were read from TI's HTML document viewer, and every advisory text from
  SLAZ169O.
- All six sheets list the same 39 advisories for revisions J, I, H, G, F, E
  and D: 36 functional, EEM20 and JTAG14 debug only, CPU19 fixed by
  compiler. The partial rows are BCL13 (F, E, D), CPU14, FLASH22, USCI16 and
  JTAG14 (E, D), FLASH21, FLASH26 and JTAG13 (D) and XOSC8 (G to D); the
  records follow the tables.
- Section 5.3 says the devices do not support reading the hardware revision
  from memory, so the maps use the package marking.
- BCL13, BCL16, CPU14, CPU19, CPU45, FLASH21, FLASH22, FLASH26, JTAG13,
  JTAG14, PORT10, USCI16, USCI21 and USCI27 are new summaries. The others
  reuse the SLAZ440K records (MSP430G2553), SLAZ417I for XOSC8, SLAZ112I
  for FLASH24, FLASH27 and FLASH36 and SLAZ363L for TB2, TB16 and TB24,
  after the SLAZ169O texts were compared (TB16, XOSC5, XOSC8, FLASH27).
- PORT10's workaround is "None" with the advice not to set PxSEL.y and
  PxREN.y together, so its status is partial. FLASH21 and FLASH26 (wrong
  reads of information memory or main flash on revision D) have no
  workaround. USCI21's BRCLK limits are in figures; the record points to them.
- Every revision history ends "Changes from October 9, 2019 to May 11,
  2021", so 2021-05-11 is used. The HTML titles of SLAZ166, SLAZ168 and
  SLAZ169 also name MSP430F2252-Q1, MSP430F2272-Q1 and MSP430F2274-EP; as on
  the MSP430G2xx sheets, only the base part is recorded.

### MSP430F2112, F2122, F2132 and MSP430F2101, F2111, F2121, F2131 (SLAZ157 to SLAZ163)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ159, MSP430F2112 Microcontroller Errata | N (2021-05-11) | 29 |
| SLAZ161, MSP430F2122 Microcontroller Errata | N (2021-05-11) | 29 |
| SLAZ163, MSP430F2132 Microcontroller Errata | N (2021-05-11) | 29 |
| SLAZ157, MSP430F2101 Microcontroller Errata | J (2021-05-11) | 38 |
| SLAZ158, MSP430F2111 Microcontroller Errata | J (2021-05-11) | 38 |
| SLAZ160, MSP430F2121 Microcontroller Errata | J (2021-05-11) | 38 |
| SLAZ162, MSP430F2131 Microcontroller Errata | J (2021-05-11) | 38 |

- Found through web searches that returned each sheet's HTML pages. The
  advisory tables (sections 1 to 4), section 5.3 and the revision histories
  were read from TI's HTML document viewer; the advisory texts from SLAZ159N
  and SLAZ157J.
- SLAZ159, SLAZ161 and SLAZ163 (MSP430F21x2) list the same 29 advisories for
  revisions B and A, all on both except BCL13 (A only). FLASH19 (EEI erase
  from RAM does not resume correctly), PORT12 (PUC sets PxIFG) and USCI28
  (I2C flag cleared within 6 cycles of its request calls the reset vector)
  are new summaries; the rest reuse the SLAZ169O records.
- SLAZ157, SLAZ158, SLAZ160 and SLAZ162 (MSP430F21x1) list the same 38
  advisories for revisions L, K, J, I, H, G, E, D and C; their tables have
  no revision F column, so the maps have none either. BSL5 is the one
  preprogrammed-software advisory. Seventeen summaries are new (BCL6, BCL8
  to BCL11, BSL5, CPU5, CPU6, CPU11 to CPU13, FLASH17 to FLASH20, JTAG15,
  PORT8); the others reuse SLAZ169O, SLAZ440K (CPU4), SLAZ417I (FLASH16,
  BCL14) and SLAZ112I, after the FLASH16 and BCL14 texts were compared.
- The partial rows follow the HTML tables: BCL14 marks only the newer
  revisions H to L, CPU14 only E and G, and XOSC8 C to J, so their fixed
  revisions are none, H and K.
- BCL6 (DCO calibration constants off by up to 2 %) affects every revision C
  device but revision D only from nine lot trace codes, so its records give
  D as partially affected.
- Section 5.3 says the devices do not support reading the hardware revision
  from memory, so the maps use the package marking. The revision histories
  end "Changes from April 24, 2019 to May 11, 2021" (F21x2) and "Changes
  from May 29, 2018 to May 11, 2021" (F21x1), so 2021-05-11 is used. The
  HTML title of SLAZ163 also names MSP430F2132-EP; only the base part is
  recorded.

### MSP430F2001, F2011, F2002, F2012, F2003 and F2013 (SLAZ151 to SLAZ156)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ151, MSP430F2001 Microcontroller Errata | H (2021-05-11) | 20 |
| SLAZ154, MSP430F2011 Microcontroller Errata | H (2021-05-11) | 20 |
| SLAZ152, MSP430F2002 Microcontroller Errata | I (2021-05-11) | 21 |
| SLAZ155, MSP430F2012 Microcontroller Errata | I (2021-05-11) | 21 |
| SLAZ153, MSP430F2003 Microcontroller Errata | I (2021-05-11) | 26 |
| SLAZ156, MSP430F2013 Microcontroller Errata | I (2021-05-11) | 26 |

- Found through web searches that returned each sheet's HTML pages. The
  advisory tables (sections 1 to 4), section 5.3 and the revision histories
  were read from TI's HTML document viewer; the new advisory texts from
  SLAZ151H (SBW1, TA17) and SLAZ156I (SDA2, SDA3, TA17, USI1 to USI5).
- MSP430F2001 and F2011 (SLAZ151H, SLAZ154H) list the same 20 advisories for
  revisions A to G; MSP430F2002 and F2012 (SLAZ152I, SLAZ155I) the same 21
  (no TA17, plus USI4 and USI5); MSP430F2003 and F2013 (SLAZ153I, SLAZ156I)
  the same 26 for revisions B to G (their tables have no revision A column).
  Each sheet has EEM20 as its debug-only advisory, CPU4 as its
  compiler-fixed one and nothing in section 2.
- New summaries: SBW1 (Spy-Bi-Wire defect raises supply current), TA17
  (CCI0B not connected to ACLK), SDA2 (SD16_A reference drift above
  50 ppm/°C, trimmed by writing 0x61 to 0xBF), SDA3 (SD16INTDLYx other than
  00 gives wrong results), USI1 (USICKCTL not writable while counting), USI2
  and USI3 (I2C slave SCL handling). BCL9 to BCL11, BCL14 and FLASH16 reuse
  the SLAZ157J records, USI4 and USI5 the SLAZ417I ones after the texts were
  compared on SLAZ156I, and the rest SLAZ169O, SLAZ440K or SLAZ417I.
- BCL14 marks only the newer revisions (D to G, or E to G), so it has no
  fixed revision; XOSC8 stops at E (F20x1, F20x3) or D (F20x2).
- Section 5.3 says the devices do not support reading the hardware revision
  from memory, so the maps use the package marking. The revision histories
  end "Changes from May 29, 2018 to May 11, 2021", so 2021-05-11 is used.
  The HTML title of SLAZ156 also names MSP430F2013-EP; only the base part is
  recorded.

### MSP430F233, F235, F2410, F247, F2471, F248, F249 and MSP430F2330, F2350, F2370 (SLAZ170 to SLAZ175, SLAZ180 to SLAZ182, SLAZ184)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ170, MSP430F233 Microcontroller Errata | P (2021-05-11) | 36 |
| SLAZ172, MSP430F235 Microcontroller Errata | P (2021-05-11) | 36 |
| SLAZ175, MSP430F2410 Microcontroller Errata | P (2021-05-11) | 36 |
| SLAZ180, MSP430F247 Microcontroller Errata | P (2021-05-11) | 36 |
| SLAZ184, MSP430F249 Microcontroller Errata | P (2021-05-11) | 36 |
| SLAZ182, MSP430F248 Microcontroller Errata | P (2021-05-11) | 36 |
| SLAZ181, MSP430F2471 Microcontroller Errata | P (2021-05-11) | 35 |
| SLAZ171, MSP430F2330 Microcontroller Errata | O (2021-05-11) | 41 |
| SLAZ173, MSP430F2350 Microcontroller Errata | O (2021-05-11) | 41 |
| SLAZ174, MSP430F2370 Microcontroller Errata | O (2021-05-11) | 41 |

- Found through web searches that returned each sheet's HTML pages. The
  advisory tables (sections 1 to 4), section 5.3 and the revision histories
  were read from TI's HTML document viewer; the new advisory texts from
  SLAZ170P and SLAZ171O.
- SLAZ170P, SLAZ172P, SLAZ175P, SLAZ180P, SLAZ182P and SLAZ184P (MSP430F233,
  F235, F2410, F247, F248, F249) list the same 36 advisories for revisions A
  to E; SLAZ181P (MSP430F2471) lists the same set without ADC25, 35 in all. New summaries: BCL15 (XT2 sourcing MCLK or SMCLK can
  glitch after LPM3), COMP2 (CAPD bits follow CAx numbers), FLASH25
  (marginal read mode cleared by flash accesses), JTAG23 (PSA checksum
  clears marginal read mode), PORT11 (P3.6 pull-up on bit 0) and XOSC6 (XT2
  fault logic misses 0 to 30 kHz). ADC25 reuses the SLAZ363 record after the
  texts were compared.
- SLAZ171O, SLAZ173O and SLAZ174O (MSP430F2330, F2350, F2370) list the same
  41 advisories for revisions C, E, F and G; their tables have no revision D
  column, so the maps have none either. New summaries: USCI15 (RXBUF overrun
  not flagged), USCI17 (UCSTOE set early in auto-baud mode) and USCI18
  (framing error taken as break in auto-baud mode). USCI29 reuses the
  SLAZ429 record after the texts were compared.
- The partial rows follow the HTML tables: USCI29 marks only revisions F
  and G, so it has no fixed revision; CPU19 and USCI27 stop at E, XOSC8 at
  F on the F23x0 sheets.
- Section 5.3 says the devices do not support reading the hardware revision
  from memory, so the maps use the package marking. The revision histories
  end "Changes from October 9, 2019 to May 11, 2021", so 2021-05-11 is used.
  The HTML title of SLAZ184 also names MSP430F249-EP; only the base part is
  recorded.

### MSP430F2416 to F2419, MSP430F2616 to F2619, MSP430F2481 and F2491 (SLAZ176 to SLAZ179, SLAZ183, SLAZ185, SLAZ186 to SLAZ189)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ176, MSP430F2416 Microcontroller Errata | T (2021-05-19) | 36 |
| SLAZ177, MSP430F2417 Microcontroller Errata | T (2021-05-19) | 36 |
| SLAZ178, MSP430F2418 Microcontroller Errata | T (2021-05-19) | 36 |
| SLAZ179, MSP430F2419 Microcontroller Errata | S (2021-05-19) | 36 |
| SLAZ186, MSP430F2616 Microcontroller Errata | T (2021-05-19) | 40 |
| SLAZ187, MSP430F2617 Microcontroller Errata | T (2021-05-19) | 40 |
| SLAZ188, MSP430F2618 Microcontroller Errata | T (2021-05-19) | 40 |
| SLAZ189, MSP430F2619 Microcontroller Errata | T (2021-05-19) | 40 |
| SLAZ183, MSP430F2481 Microcontroller Errata | P (2021-05-11) | 35 |
| SLAZ185, MSP430F2491 Microcontroller Errata | P (2021-05-11) | 35 |

- Found through web searches that returned each sheet's HTML pages. The
  advisory tables (sections 1 to 4), section 5.3 and the revision histories
  were read from TI's HTML document viewer; the new advisory texts from
  SLAZ176T (CPU8) and SLAZ186T (DMA3, DMA13).
- The MSP430F241x sheets list the same 36 advisories and the MSP430F261x
  sheets the same 40 (the F241x set plus DAC4, DMA3, DMA4 and DMA13), all
  for revisions H, F and E; the tables have no revision G column, so the
  maps have none either. Section 4 holds CPU8, CPU16 and CPU19, section 3
  JTAG23, section 2 nothing.
- New summaries: CPU8 (odd SP value has its LSB cleared on first use; IAR
  and the TI compiler are listed as not affected, MSP430-GCC needs
  -msilicon-errata=cpu8), DMA3 (16-bit read-modify-write corrupts DMAxSA or
  DMAxDA) and DMA13 (DMAONFETCH = 0 can upset code execution). CPU16 reuses
  SLAZ281, DMA4 SLAZ281 and DAC4 SLAZ363 after the texts were compared; the
  rest reuse the MSP430F233 (SLAZ170P) and MSP430F2274 (SLAZ169O) records.
- Section 5.3 says the devices do not support reading the hardware revision
  from memory, so the maps use the package marking. The revision histories
  end "Changes from April 21, 2020 to May 19, 2021" (SLAZ179S: from February
  20, 2020), so 2021-05-19 is used.
- SLAZ183P (MSP430F2481) and SLAZ185P (MSP430F2491) list the same 35
  advisories as SLAZ181P (MSP430F2471) for revisions A to E and reuse its
  records; their histories end "Changes from October 9, 2019 to May 11,
  2021", so 2021-05-11 is used.

### MSP430FR5857/FR5867/FR58471/FR58671 and MSP430FR5888/FR5889/FR58891/FR6887/FR6889

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ455, MSP430FR5857 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ459, MSP430FR5867 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ604, MSP430FR58471 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ603, MSP430FR58671 Microcontroller Errata | Z (2021-08-27) | 46 |
| SLAZ527, MSP430FR5889 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ528, MSP430FR5888 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ529, MSP430FR58891 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ522, MSP430FR6887 Microcontroller Errata | AA (2021-08-27) | 46 |
| SLAZ521, MSP430FR6889 Microcontroller Errata | AA (2021-08-27) | 46 |

- SLAZ528, SLAZ527, SLAZ529 and SLAZ522 were found through the product pages
  of their parts, linked from the MSP-TS430RGZ48C page. All four tables, TLV
  values and revision histories come from the HTML viewer. SLAZ455 and
  SLAZ459 were cross-checked against the PDF advisory list as well.
- SLAZ455, SLAZ459, SLAZ604 and SLAZ603 carry the same tables, revisions
  (F, G, H = TLV 30h, 31h, 40h) and marks as SLAZ453Z, so they reuse the
  SLAZ601Z summaries. The PDF text of SLAZ459 loses one PMM24 check mark;
  the HTML table shows PMM24 on G and F only, as in the other FR58xx sheets.
- SLAZ521AA (MSP430FR6889), added later, was read from the HTML viewer in
  the same way and matches SLAZ522AA row for row; its records reuse the
  SLAZ522AA ones.
- SLAZ528, SLAZ527, SLAZ529 and SLAZ522 carry the SLAZ517AG tables without
  AES1, with revisions C, D, E (TLV 21h, 22h, 30h), PMM24 and EEM29 on C
  only and PMM27 on C and D. They reuse the SLAZ601Z and SLAZ517AG
  summaries. The preprogrammed-software table of these sheets is empty.
- The product pages date these sheets Oct 21, 2021; their revision
  histories end with "Changes from July 14, 2021 to August 27, 2021", so
  2021-08-27 is used.

### MSP430FR57xx (SLAZ373 to SLAZ392)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ373, MSP430FR5720 Microcontroller Errata | AG (2021-08-27) | 43 |
| SLAZ374, MSP430FR5721 Microcontroller Errata | AH (2021-08-27) | 43 |
| SLAZ375, MSP430FR5722 Microcontroller Errata | AG (2021-08-27) | 36 |
| SLAZ376, MSP430FR5723 Microcontroller Errata | AH (2021-08-27) | 36 |
| SLAZ377, MSP430FR5724 Microcontroller Errata | AG (2021-08-27) | 43 |
| SLAZ378, MSP430FR5725 Microcontroller Errata | AH (2021-08-27) | 43 |
| SLAZ379, MSP430FR5726 Microcontroller Errata | AG (2021-08-27) | 36 |
| SLAZ380, MSP430FR5727 Microcontroller Errata | AH (2021-08-27) | 36 |
| SLAZ381, MSP430FR5728 Microcontroller Errata | AG (2021-08-27) | 43 |
| SLAZ382, MSP430FR5729 Microcontroller Errata | AH (2021-08-27) | 43 |
| SLAZ383, MSP430FR5730 Microcontroller Errata | AG (2021-08-27) | 43 |
| SLAZ384, MSP430FR5731 Microcontroller Errata | AH (2021-08-27) | 43 |
| SLAZ385, MSP430FR5732 Microcontroller Errata | AG (2021-08-27) | 36 |
| SLAZ386, MSP430FR5733 Microcontroller Errata | AH (2021-08-27) | 36 |
| SLAZ387, MSP430FR5734 Microcontroller Errata | AG (2021-08-27) | 43 |
| SLAZ388, MSP430FR5735 Microcontroller Errata | AH (2021-08-27) | 43 |
| SLAZ389, MSP430FR5736 Microcontroller Errata | AG (2021-08-27) | 36 |
| SLAZ390, MSP430FR5737 Microcontroller Errata | AH (2021-08-27) | 36 |
| SLAZ391, MSP430FR5738 Microcontroller Errata | AG (2021-08-27) | 43 |
| SLAZ392, MSP430FR5739 Microcontroller Errata | AH (2021-08-27) | 43 |

- One sheet per device, SLAZ373 (MSP430FR5720) to SLAZ392 (MSP430FR5739).
  Found through web searches that returned each sheet's HTML version and
  through the product pages, which link the PDFs. The section 1 table was
  read from the HTML viewer and the section 2 to 4 tables, TLV table (Rev H
  24h, Rev J 26h) and revision history from the PDF; SLAZ386 was read from
  the HTML viewer only, and SLAZ374, SLAZ375 and SLAZ381 (whose HTML
  version was not returned) from the PDF only, where every row carries both
  check marks. Every advisory marks both revisions, so no record
  has a `fixed_in_revision`.
- Two tables: 43 advisories on the parts whose sheet lists the ADC
  advisories (ADC38, ADC39, ADC42, ADC66, ADC69, ADC71 and the
  preprogrammed-software ADC67), 36 on the others. The ADC advisories use
  ADC12 register names although the MSP430FR57xx has an ADC10_B; the
  records follow the sheets, as for SLAZ597.
- All advisory texts were read on SLAZ392AH, and the PORT26, GC4 and ADC67
  texts on each other sheet read from its PDF (SLAZ386: none). Records reuse the SLAZ601Z,
  SLAZ597V and SLAZ314AD summaries of the same ids, and the SLAZ664S GC4
  record, whose workaround has no GC1 note (these sheets do not list GC1).
  New summaries: COMP11, DMA14, GC3, RTC14, TA23, USCI44, WDG6, XOSC13 and
  EEM25; PORT26 names P1.3 and P1.4 (P1.1 and P1.2 on SLAZ597), and ADC67
  gives no lot trace code limit, so it has no `partially_affected_*`
  fields. COMP11, RTC14 and TA23 (polling an interrupt flag can miss an
  interrupt) have a `partial` workaround: TI says an ISR makes the problem
  much less likely, not that it removes it.
- The GC3 workaround lists LPM2, LPM3, LPM4 and LPM4.5 while its description
  also names LPM3.5; the record keeps both lists as printed.
- Revision histories end on August 27, 2021 ("Changes from July 14, 2021" on
  most sheets, "Changes from May 11, 2021" on SLAZ392), so 2021-08-27 is
  used; the product pages date the sheets Oct 21, 2021.

### MSP430F5252/53/55/56/58/59, MSP430F5239 and MSP430F5249

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ532, MSP430F5259 Microcontroller Errata | U (2021-08-27) | 40 |
| SLAZ533, MSP430F5258 Microcontroller Errata | U (2021-08-27) | 37 |
| SLAZ535, MSP430F5256 Microcontroller Errata | U (2021-08-27) | 37 |
| SLAZ536, MSP430F5255 Microcontroller Errata | U (2021-08-27) | 40 |
| SLAZ538, MSP430F5253 Microcontroller Errata | U (2021-08-27) | 40 |
| SLAZ539, MSP430F5252 Microcontroller Errata | U (2021-08-27) | 37 |
| SLAZ544, MSP430F5239 Microcontroller Errata | T (2021-05-11) | 38 |
| SLAZ548, MSP430F5249 Microcontroller Errata | T (2021-05-11) | 41 |

- Found through the product pages linked from the MSP-TS430RGZ48C tool page
  (its second half, from character 100000, lists the MSP430F1xx to F53xx
  product pages). The tables, TLV values and revision histories come from the
  HTML viewer.
- SLAZ533, SLAZ535 and SLAZ539 carry exactly the SLAZ537U table, SLAZ532,
  SLAZ536 and SLAZ538 exactly the SLAZ534U table, and SLAZ544 exactly the
  SLAZ543T table, so they reuse those summaries. SLAZ532 carries the
  revision history "Changes from May 11, 2021 to August 27, 2021", the others
  "Changes from July 14, 2021 to August 27, 2021".
- SLAZ548 is the SLAZ543T table plus ADC39, ADC42 and ADC69, whose PDF text
  was read: ADC39 uses ADC10 names, ADC42 and ADC69 ADC12 names, as in
  SLAZ534U, whose summaries they reuse.
- The product pages date SLAZ544 and SLAZ548 Jun 3, 2021 and the others
  Oct 21, 2021; the revision histories are used for the dates.
- Sheets whose advisory texts were not reread in the PDF (only their tables,
  ids and revision history were compared) now say so in the file header.
  This also corrects the headers of SLAZ604, SLAZ603, SLAZ527, SLAZ528,
  SLAZ529 and SLAZ522 from the previous batch, which claimed a PDF reading.

### MSP430F5333, F5336, F5340, F5341, F5342, F5500, F5504, F5505

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ274, MSP430F5333 Microcontroller Errata | AB (2021-09-02) | 49 |
| SLAZ446, MSP430F5336 Microcontroller Errata | AB (2021-09-02) | 50 |
| SLAZ276, MSP430F5340 Microcontroller Errata | AC (2021-05-19) | 76 |
| SLAZ277, MSP430F5341 Microcontroller Errata | AC (2021-05-19) | 76 |
| SLAZ278, MSP430F5342 Microcontroller Errata | AC (2021-05-19) | 76 |
| SLAZ291, MSP430F5500 Microcontroller Errata | AC (2021-08-27) | 62 |
| SLAZ295, MSP430F5504 Microcontroller Errata | AC (2021-08-27) | 66 |
| SLAZ296, MSP430F5505 Microcontroller Errata | AC (2021-08-27) | 66 |

- Found through each part's product page, or, where the page did not show
  the link (MSP430F5336, MSP430F5342, MSP430F5500), through a web search
  that returned the sheet. The section 1 to 4 tables were read from the
  HTML viewer, and each sheet's advisory list, TLV table, revision history
  and sample advisory texts from its PDF.
- SLAZ274 and SLAZ446 have the same advisories and marks as SLAZ275AB
  (MSP430F5335) and SLAZ447AB (MSP430F5338), revisions D and E (22h, 23h).
  SLAZ276 to SLAZ278 list the SLAZ268AB (MSP430F5324) advisories and marks
  without LDO1, revisions C to K (12h to 19h, no J). SLAZ295 and SLAZ296
  match SLAZ297AC (MSP430F5506) and SLAZ291 matches SLAZ293AC
  (MSP430F5502), revisions C to F (12h to 15h). The records reuse the
  summaries of those sheets.
- Dates come from the revision histories: "Changes from August 27, 2021 to
  September 2, 2021" (SLAZ274, SLAZ446), "Changes from April 24, 2019 to
  May 19, 2021" (SLAZ276 to SLAZ278) and "Changes from July 14, 2021 to
  August 27, 2021" (SLAZ291, SLAZ295, SLAZ296). The product pages date the
  MSP430F534x sheets Jun 9, 2021; the history date is used.

### MSP430F5636, MSP430F5638 and MSP430F6634 to MSP430F6638

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ321, MSP430F5636 Microcontroller Errata | AD (2021-09-02) | 54 |
| SLAZ323, MSP430F5638 Microcontroller Errata | AD (2021-09-02) | 54 |
| SLAZ332, MSP430F6634 Microcontroller Errata | AC (2021-09-02) | 55 |
| SLAZ333, MSP430F6635 Microcontroller Errata | AC (2021-09-02) | 55 |
| SLAZ334, MSP430F6636 Microcontroller Errata | AD (2021-09-02) | 56 |
| SLAZ335, MSP430F6637 Microcontroller Errata | AD (2021-09-02) | 56 |
| SLAZ336, MSP430F6638 Microcontroller Errata | AD (2021-09-02) | 56 |

- Found through each part's product page (www.ti.com/product/<part>). The
  section 1 to 4 tables, the TLV table (D 22h, E 23h) and the revision
  history were read from the HTML viewer, and each sheet's advisory list
  from its PDF, with two to six sample advisory texts per sheet (SLAZ334:
  the list only).
- SLAZ321 and SLAZ323 list the same 54 advisories with the same marks as
  SLAZ322AD (MSP430F5637). The MSP430F663x sheets add LCDB5 and LCDB6 after
  DMA10; SLAZ332 and SLAZ333 (MSP430F6634, MSP430F6635) also lack DAC5.
  ADC25, USB11, BSL6 and BSL7 mark revision D only, so they are fixed in E.
  The records reuse the SLAZ322AD summaries, and the SLAZ327AC ones for
  LCDB5 and LCDB6.
- TI's document viewer served a copy of SLAZ334AD whose tables had lost
  their check marks, so its tables were read from the PDF. Every row there
  has two marks except ADC25, USB11, BSL6 and BSL7, which have one whose
  column the extracted text does not show; it is taken as D, as in the HTML
  tables of SLAZ335AD and SLAZ336AD, and the CI table check compares it with
  the PDF.
- Every sheet's revision history ends on September 2, 2021 (SLAZ336:
  "Changes from May 19, 2021 to September 2, 2021", the others "Changes from
  August 27, 2021 to September 2, 2021"), so 2021-09-02 is used; the product
  pages date the sheets Oct 21, 2021.

### MSP430F5632 to MSP430F5634 and MSP430F6630 to MSP430F6633

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ317, MSP430F5632 Microcontroller Errata | AC (2021-09-02) | 50 |
| SLAZ318, MSP430F5633 Microcontroller Errata | AC (2021-09-02) | 53 |
| SLAZ319, MSP430F5634 Microcontroller Errata | AC (2021-09-02) | 53 |
| SLAZ328, MSP430F6630 Microcontroller Errata | AC (2021-09-02) | 52 |
| SLAZ329, MSP430F6631 Microcontroller Errata | AC (2021-09-02) | 52 |
| SLAZ330, MSP430F6632 Microcontroller Errata | AC (2021-09-02) | 52 |
| SLAZ331, MSP430F6633 Microcontroller Errata | AC (2021-09-02) | 55 |

- Found through each part's product page, or, where the page did not show
  the link (MSP430F5633, MSP430F6630, MSP430F6633), through a web search
  that returned the sheet. The section 1 to 4 tables were read from the
  HTML viewer, and each sheet's advisory list, TLV table (D 22h, E 23h),
  revision history and sample advisory texts from its PDF.
- All seven lack DAC5. MSP430F5632 and MSP430F6630 to MSP430F6632 have no
  ADC, and their sheets also drop ADC25, ADC42 and ADC69. The MSP430F663x
  sheets add LCDB5 and LCDB6 after DMA10, so SLAZ331 has the SLAZ332 table.
  USB11, BSL6 and BSL7 (and ADC25 where listed) mark revision D only, so
  they are fixed in E. The records reuse the SLAZ322AD summaries, and the
  SLAZ327AC ones for LCDB5 and LCDB6.
- Every revision history ends "Changes from August 27, 2021 to September
  2, 2021", so 2021-09-02 is used.
