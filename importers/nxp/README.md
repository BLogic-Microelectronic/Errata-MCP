# NXP data (reference only)

NXP's terms of use allow its documents to be reproduced only unmodified and
for personal, non-commercial use. A summary in our own words is a
modification, so the NXP records are reference-only records (schema v0.3,
`SCHEMA_PROPOSALS.md` P18): each keeps the erratum id (`vendor_ref`), the
affected and fixed revisions, our own peripheral class, and the locator in the
document. No title, description or workaround from the document is stored,
and the tools tell agents to read the cited section.

There is no importer script. The records were written by hand on 2026-12-13
from the summary tables and section headings of each errata sheet, read twice
on nxp.com; the values are checked by `tests/query/test_nxp_reference_data.py` and
`tests/query/test_nxp_lpc176x_data.py`, `tests/query/test_nxp_lpc177x8x_data.py`,
`tests/query/test_nxp_lpc43x0_data.py`, `tests/query/test_nxp_lpc18x0_data.py`,
`tests/query/test_nxp_lpc8xx_data.py`, `tests/query/test_nxp_mcxa_data.py`,
`tests/query/test_nxp_kinetisk_data.py` and `tests/query/test_nxp_imxrt1060_data.py`. A sheet that prints only a month (or
no date) is cited with `YYYY-MM` (or null) under schema v0.4 (P21); no day is
filled in.

| Chips | Document | Revision (date) | Records |
| --- | --- | --- | --- |
| LPC55S6x | ES_LPC55S6x | Rev. 2.8 (2023-12-19) | 35 |
| i.MX RT1170 (silicon A) | IMXRT1170ACE | Rev. 1.6 (2024-10-24) | 31 |
| LPC1769/68/67/66/65/64/63 | ES_LPC176X | Rev. 10.6 (2022-01-11) | 18 |
| LPC177x/8x | ES_LPC177X_8X | Rev. 4.2 (2022-01-11) | 16 |
| LPC43x0 | ES_LPC43X0 | Rev. 7.2 (2023-02-07) | 28 |
| LPC18x0 | ES_LPC18X0 | Rev. 7.2 (2019-09-20) | 28 |
| LPC845/844 | ES_LPC84X | Rev. 1.3 (2019-11-05) | 1 |
| LPC804 | ES_LPC804 | Rev. 1.3 (2019-12-12) | 2 |
| MCX A17x (mask 0P25N) | MCXA174VLL_0P25N | Rev. 1.1 (2026-04-29) | 9 |
| MCX A15x/A14x (mask 0P29K) | MCXA156VLL_0P29K | Rev. 2.0 (2025-11-24) | 13 |
| MCX N94x/N54x (mask 1P02G) | MCXNx4x_1P02G | Rev. 2.0 (2025-01-23) | 33 |
| Kinetis K64F/K63F/K24F (mask 1N83J) | Kinetis_K_1N83J | Rev. 1 (2017-09) | 34 |
| i.MX RT1060 (silicon A) | IMXRT1060CE_A | Rev. 1.3 (undated) | 22 |
| i.MX RT1060 (silicon B) | IMXRT1060CE_B | Rev. 1.1 (undated) | 20 |

## LPC55S6x

- Sections 3 (functional problems, Table 1) and 5 (errata notes, Table 3);
  section 4 (AC/DC deviations) lists none. `source.section` and `page` are
  the section heading and its page.
- Revisions 0A and 1B. The sheet tells them apart by the package marking only,
  so the revision map has no register value and lists `revisions` as
  unverified.
- CMP.1: the sheet says the fix is planned for 1B; `fixed_in_revision` is
  unverified. ROM.9: the fix comes with a later ROM bootloader, not a silicon
  revision, so `fixed_in_revision` is null. ROM.10 to ROM.12 affect 1B parts
  from some date codes only (tag `date-code`); all of 1B is listed as
  affected.
- Peripheral classes: ROM and ISP entries are `rom`, PowerQuad is `dsp`, USB
  entries are `usb_otg`.

## i.MX RT1170

- All 31 errata of Table 3 (silicon errata), including the five Arm core
  errata of Table 2. The sheet lists errata by id, so `source.section` is the
  id itself.
- The sheet covers silicon A only and names no fix, no part numbers and no way
  to read the revision. `MIMXRT117x` is our own part-number pattern
  (`part_numbers` unverified), and the revision map lists `revisions`,
  `id_source` and `part_numbers` as unverified. A later design revision
  announced in a separate NXP change notice is not covered.
- Peripheral classes follow the module column of Table 3 (FlexSPI `qspi`,
  CAAM `crypto`, QDC `timer`, GPC `power`, OCRAM `ram`, LCDIFv2 `lcd`, ROM
  `rom`). SNVS is filed under `rtc` and marked unverified. The module name is
  kept as a tag.

## LPC176x

- Errata sheet ES_LPC176X Rev. 10.6: revision history "10.6 20220111", page
  footers "11 January 2022". Read twice on nxp.com on 2026-12-13.
- Section 3 (Table 2, 16 functional problems) and section 5 (Table 4, two
  errata notes); section 4 (AC/DC deviations) lists none. `page` is the page
  footer where the section starts; the contents list is one lower from
  section 3 on.
- Revisions (section 1, Table 1): field R of the third marking line is `-`
  (initial), `A` or `C` (third revision, LQFP100 and TFBGA100 only). The
  revision name `-` needs P20. No register value is given.
- The sheet has no "fixed" column. `fixed_in_revision` is the first later
  revision whose column is not ticked; null where `-`, `A` and `C` are all
  ticked.
- Ethernet.1, I2S.1, USB.1 and Note.1 apply to some part numbers only (table
  footnotes and headings); their `part_numbers` list just those.
- Peripheral classes: IBAT and VDD(REG)(3V3) are `power`, MCPWM is `pwm`,
  PCLKSELx and PLL0 are `clock`, USB and Note.1 are `usb_otg`, Note.2 is
  `gpio`.

## LPC177x/8x

- Errata sheet ES_LPC177X_8X Rev. 4.2: revision history "4.2 20220111", page
  footers "11 January 2022". Read three times on nxp.com on 2026-12-13.
- Section 3 (Table 2, 14 functional problems), section 4 (Table 3, one AC/DC
  deviation, DPD.1) and section 5 (Table 4, one errata note). Data is in
  `data/nxp/lpc177x8x/` (family `lpc177x8x`, since a family slug in a record
  id cannot hold `_` or `/`).
- Revisions (section 1, Table 1): field R of the third marking line is `-`
  (initial), `A`, `E` or `F`. The Table 2 footnote says `F` applies to
  LPC1774FBD144 only. No register value is given.
- The tables list revision identifiers, not a "fixed" column. DPD.1 says it
  was fixed in `A`; elsewhere `fixed_in_revision` is the first later revision
  not listed (`F` after `E`), null where all four are listed. On parts other
  than LPC1774FBD144 an erratum fixed in `F` stays.
- `part_numbers` are the eight base part numbers from the document keywords.
  The sheet does not narrow any entry to some parts, so all records list all
  eight.
- Peripheral classes: APB is `system`, IAP is `flash`, ISP is `rom`, IBAT,
  PBOOST and DPD are `power`, USB is `usb_otg`, WDT is `watchdog`, Note.1 is
  `gpio`.

## LPC43x0

- Errata sheet ES_LPC43X0 Rev. 7.2: revision history "7.2 20230207", page
  footers "February 7, 2023". Read three times on nxp.com on 2026-12-13.
- Section 3 (Table 2, 25 functional problems) and section 4 (Table 3, three
  AC/DC deviations). Table 4 (errata notes) is empty. Data is in
  `data/nxp/lpc43x0/` (family `lpc43x0`).
- Revisions (section 1, Table 1): field R of the last marking line is `A`
  (initial), `C`, `D` or `F`. No register value is given.
- The tables list revision identifiers, not a "fixed" column. OTP.2 says it
  is fixed in `D`, USBROM.1 that it exists in `A` only; elsewhere
  `fixed_in_revision` is the first later revision not listed, null where the
  row runs to `F`. IDDA.1 lists `C`, `D` and `F`, not `A`.
- ISP.2 lists `C` only with boot ROM 11.2 and SRAM.1 lists `C` only with a
  date code of 1315 or earlier. A reference-only record cannot hold the
  condition, so both keep `C` as affected.
- Table 3 lists PWR.1 under section 4.2; its text is section 4.3, which the
  record cites.
- `part_numbers` are the five base part numbers from the document keywords.
  The sheet does not narrow any entry to some parts. EMC.2 and RTC.1 are about
  the LQFP144 package and USB.1 about USB0 only; the sections say so.
- Peripheral classes: BOOT, ISP and USBROM are `rom`, EMC is `fsmc`, IAP is
  `flash`, IDDA, PMC, IBAT and PWR are `power`, MCPWM is `pwm`, OTP is
  `efuse`, SPIFI is `qspi`, SRAM is `ram`, USB (USB0, high-speed OTG) is
  `usb_otg_hs`, SD/MMC is `sdio`.

## LPC18x0

- Errata sheet ES_LPC18X0 Rev. 7.2 (flashless LPC1850/30/20/10): revision
  history "7.2 20190920", page footers "20 September 2019". Read three times
  on nxp.com on 2026-12-13.
- Section 3 (Table 2, 24 functional problems) and section 4 (Table 3, four
  AC/DC deviations). Table 4 (errata notes) is empty. Data is in
  `data/nxp/lpc18x0/` (family `lpc18x0`).
- Revisions (section 1, Table 1): field R of the third marking line is `A`
  (initial), `C`, `D` or `F`. No register value is given.
- The same rules as LPC43x0: OTP.2 is fixed in `D`, USBROM.1 exists in `A`
  only, elsewhere `fixed_in_revision` is the first later revision not
  listed. IDDA.1 lists `C`, `D` and `F`, not `A`. ISP.2 (boot ROM 11.2) and
  SRAM.1 (date code 1315 or earlier) keep `C` as affected.
- `part_numbers` are the four base part numbers from the document keywords.
  EMC.1 and RTC.1 are about the LQFP144 package and USB.1 about USB0 only;
  the sections say so.
- Peripheral classes are those of LPC43x0.

## LPC84x and LPC804

- Errata sheet ES_LPC84X Rev. 1.3: revision history "1.3 20191105", first
  page and footers "5 November 2019". Table 1 has one revision, `1A` (boot
  ROM 13.1); Table 2 has ROM.1 for `1A`; Tables 3 and 4 are empty. Data is in
  `data/nxp/lpc84x/` (parts LPC845 and LPC844).
- Errata sheet ES_LPC804 Rev. 1.3: first page, footers and "Date of release"
  say "12 December 2019"; the revision history row says "20191211". The
  records use the printed release date. Revisions `1A`, `1B` and `1C`; DPD.1
  (`1A`, fixed in `1B`) and VDD.1 (`1A` and `1B`, fixed in `1C`). Data is in
  `data/nxp/lpc804/`.
- Both sheets tell revisions apart by the package marking only, so the
  revision maps have null id values and list `revisions` as unverified, as
  for LPC55S6x.
- Peripheral classes: ROM.1 is `rom`; DPD.1 and VDD.1 are `power`.
- Each sheet read twice on nxp.com on 2026-12-13.

## MCX A

- Mask set errata MCXA174VLL_0P25N Rev. 1.1 and MCXA156VLL_0P29K Rev. 2.0:
  the first page, page footers and "Date of release" print 29 April 2026 and
  24 November 2025; the revision history tables give only "4/2026" and
  "11/2025". Each read twice on 2026-12-13. MCXA156VLL_0P29K was read on
  nxp.com.cn (NXP's China site), because the same path on www.nxp.com did not
  load here; the records cite the www.nxp.com address, as the link check
  expects.
- Data is in `data/nxp/mcxa/` (family `mcxa`), one errata file and one
  revision map per mask set. The only revision is the mask set; neither sheet
  says how to read it, so id values are null and `revisions` and `id_source`
  are unverified, as for i.MX RT1170. No erratum names a fix.
- `part_numbers` are the products listed under each mask set (8 and 17).
  MCXA156VLL, the part in the second document's name, is not in its list.
- The locator is the erratum id and the page its entry starts on.
- Peripheral classes: Core and the Arm Cortex-M33 errata are `core`, the
  DWT/ETM entry is `debug`, LPSPI is `spi`, LPUART is `usart`, FlexCAN is
  `can`, CDOG is `watchdog`, the ISP pin entries are `rom`.

## MCX N

- Mask set errata MCXNx4x_1P02G Rev. 2.0: the first page and footers print
  23 January 2025; the revision history gives only "1/2025". Read from the
  PDF the maintainer supplied (its sha256 is in `sources/nxp.yaml`); the
  www.nxp.com address the records cite is the one a web search lists for it.
- Data is in `data/nxp/mcxn/` (family `mcxn`): 33 errata, every entry of
  Table 2. The only revision is the mask set; the sheet does not say how to
  read it, so the id value is null and `revisions` and `id_source` are
  unverified, as for MCX A. Mask 0P02G has its own sheet and is not in the
  data yet. No erratum names a fix.
- `part_numbers` are the 12 products listed for mask 1P02G.
- Peripheral classes: Core is `core`, DWT/ETM and CoreSight AHB-AP are
  `debug`, CDOG is `watchdog`, DCDC is `power`, ENC is `timer`, ENET is
  `ethernet`, FlexCAN is `can`, I3C is `i3c`, LPSPI is `spi`, LPUART is
  `usart`, NPX is `crypto`, SAI is `sai`, SRAM is `ram`, uSDHC is `sdio`.

## Kinetis K (mask 1N83J)

- Mask set errata Kinetis_K_1N83J Rev. 1: the first page and footers print
  "Rev. 1 SEP 2017" and no day; the revision history lists the initial
  release of 13 JAN 2014 and the 14 errata added for Rev. 1. The date is
  `2017-09` (schema 0.4).
  Read twice on nxp.com on 2026-12-13.
- Data is in `data/nxp/kinetisk/` (family `kinetisk`; an underscore is not
  allowed in record ids). The only revision is the mask set; the sheet does
  not say how to read it, so the id value is null and `revisions` and
  `id_source` are unverified, as for MCX A. No erratum names a fix.
- `part_numbers` are the 15 products the sheet lists for mask 1N83J: MK64FN1M0
  and MK64FX512 (FRDM-K64F carries an MK64FN1M0VLL12), MK63FN1M0 and
  MK24FN1M0 parts.
- All 34 errata of the summary table; the locator is the erratum id and the
  page its entry starts on. The closing page prints the document number as
  "KINETIS_K_1N88J", which does not match the mask named everywhere else;
  the records use the 1N83J name and link.
- Peripheral classes: AWIC and LLWU are `power`, CJTAG and JTAG `debug`, Core
  `core`, eDMA `dma`, FTM and PIT `timer`, I2C `i2c`, MCG `clock`, SDHC
  `sdio`, SUBFAMID `system`, UART `usart`, USB and USBOTG `usb_otg`, WDOG
  `watchdog`. The module name is kept as a tag.

## i.MX RT1060

- Chip errata IMXRT1060CE_A Rev. 1.3 (silicon A, 22 errata) and
  IMXRT1060CE_B Rev. 1.1 (silicon B, 20 errata). Neither prints a release
  date, only "(c) 2021", so `source.date` is null (undated, schema 0.4) and
  citations say "undated". Each read twice on nxp.com on 2026-12-13.
- Data is in `data/nxp/imxrt/errata-imxrt1060.yaml` (family `imxrt`, beside
  RT1170) and `revisions-imxrt1060.yaml`. Each sheet covers one revision,
  named only in its title, so an erratum on both sheets has one record per
  sheet. No erratum names a fix. ERR006032 and ERR050101 are on the A sheet
  only; the B sheet does not say they are fixed, so `fixed_in_revision` stays
  null.
- The sheets name no part numbers. `MIMXRT1061` and `MIMXRT1062` are our own
  (the RT1060 parts, as on Teensy 4.x) and unverified; RT1064 is left out. The
  revision map lists A and B with no register value, unverified like RT1170.
- The locator is the erratum id and the printed page its entry starts on.
- Peripheral classes: BEE `crypto`, CCM `clock`, Core and Cortex-M7 `core`,
  ERR006223 (WAIT/STOP with power gating, no module prefix) `power`, FlexCAN
  `can`, FlexSPI `qspi`, LPSPI `spi`, PIT and QTMR `timer`, SAI `sai`, SEMC
  `fsmc`, SOC `system`, USB `usb_otg`. The module name is kept as a tag.

## Not covered

- i.MX RT1050 (IMXRT1050CE Rev. 3), RT1024 (IMXRT1024CE Rev. 2), RT1020
  (IMXRT1020CE Rev. 3) and RT1015 (IMXRT1015CE Rev. 3) print only a month and
  year; RT1010 (IMXRT1010CE Rev. 1) and RT1160 (Rev. 1.1) only a copyright
  year. Since schema v0.4 they can be added (P2, not done yet).
- KL25Z: the mask set errata KINETIS_L_2N97F (dated 23 JUL 2013) names only
  "KINETIS_L" and no part, and no NXP page found ties KL25Z to a mask set.
- MCXA153/152/143/142 (MCXA153VLH_0P07H Rev. 1.0): dated "3/2024" only.
- Other NXP families.
