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
`tests/query/test_nxp_kinetisk_data.py`, `tests/query/test_nxp_imxrt1060_data.py`,
`tests/query/test_nxp_lpc11xx_data.py`, `tests/query/test_nxp_lpc11e_u_data.py`,
`tests/query/test_nxp_lpc11u_12_13_data.py`, `tests/query/test_nxp_lpc15_175_407_data.py`,
`tests/query/test_nxp_lpc18_43_flash_data.py`,
`tests/query/test_nxp_lpc80x_83x_data.py`, `tests/query/test_nxp_lpc54_51_data.py` and
`tests/query/test_nxp_lpc55_data.py`; the ARM7/ARM9 sheets by
`tests/query/test_nxp_lpc2_32_data.py`,
`tests/query/test_nxp_lpc23_24_32_data.py`, `tests/query/test_nxp_lpc21_22_data.py`,
`tests/query/test_nxp_lpc21_23_24_data.py`, `tests/query/test_nxp_lpc2109_2292_data.py` and
`tests/query/test_nxp_lpc22_32_236x_data.py`. A sheet that prints only a month (or
no date) is cited with `YYYY-MM` (or null) under schema v0.4 (P21); no day is
filled in.

| Chips | Document | Revision (date) | Records |
| --- | --- | --- | --- |
| LPC55S6x | ES_LPC55S6x | Rev. 2.8 (2023-12-19) | 35 |
| LPC55S0x/LPC550x | LPC55S0x_LPC550x_ES | Rev. 1.7 (2023-12-19) | 7 |
| LPC55S1x/LPC551x | LPC55S1x_LPC551x_ES | Rev. 2.0 (2023-12-19) | 13 |
| LPC55S2x/LPC552x | LPC55S2x_LPC552x_ES | Rev. 2.6 (2024-07-25) | 19 |
| LPC55S3x | LPC55S3x_ES | Rev. 1.1 (2024-07-18) | 6 |
| LPC553x | LPC553x_ES | Rev. 1.7 (2025-10-13) | 7 |
| i.MX RT1170 (silicon A) | IMXRT1170ACE | Rev. 1.6 (2024-10-24) | 31 |
| LPC1769/68/67/66/65/64/63 | ES_LPC176X | Rev. 10.6 (2022-01-11) | 18 |
| LPC177x/8x | ES_LPC177X_8X | Rev. 4.2 (2022-01-11) | 16 |
| LPC43x0 | ES_LPC43X0 | Rev. 7.2 (2023-02-07) | 28 |
| LPC18x0 | ES_LPC18X0 | Rev. 7.2 (2019-09-20) | 28 |
| LPC845/844 | ES_LPC84X | Rev. 1.3 (2019-11-05) | 1 |
| LPC804 | ES_LPC804 | Rev. 1.3 (2019-12-12) | 2 |
| LPC185x/3x/2x/1x (flash) | ES_LPC185X_3X_2X_1X_FLASH | Rev. 6.8 (2019-09-24) | 22 |
| LPC435x/3x/2x/1x (flash) | ES_LPC435X_3X_2X_1X_FLASH | Rev. 6.8 (2019-09-24) | 22 |
| LPC436x (flash) | ES_LPC436X_FLASH | Rev. 2.3 (2019-09-24) | 13 |
| LPC43S70/S50/S30/S20 | ES_LPC43SX0 | Rev. 1.8 (2019-09-20) | 24 |
| LPC802 | ES_LPC802 | Rev. 1.5 (2019-09-25) | 2 |
| LPC810/811/812 | ES_LPC81XM | Rev. 3.2 (2018-04-03) | 7 |
| LPC824/822 | ES_LPC82X | Rev. 1.4 (2022-04-13) | 6 |
| LPC834/832 | ES_LPC83X | Rev. 1.2 (2022-04-13) | 5 |
| LPC54102/54101 | ES_LPC5410X | Rev. 2.4 (2024-01-19) | 7 |
| LPC54114/54113 | ES_LPC5411X | Rev. 1.9 (2024-01-25) | 15 |
| LPC540xx/LPC54S0xx | ES_LPC540XX_LPC54S0XX | Rev. 2.0 (2024-01-25) | 18 |
| LPC54018JxM/LPC54S018JxM | LPC54018JxM_LPC54S018JxM | Rev. 1.3 (2024-01-27) | 7 |
| LPC546xx | ES_LPC546XX | Rev. 2.4 (2024-01-25) | 30 |
| LPC51U68 | ES_LPC51U68 | Rev. 1.4 (2024-06-11) | 14 |
| MCX A17x (mask 0P25N) | MCXA174VLL_0P25N | Rev. 1.1 (2026-04-29) | 9 |
| MCX A15x/A14x (mask 0P29K) | MCXA156VLL_0P29K | Rev. 3.0 (2026-11-11) | 15 |
| MCX N94x/N54x (mask 1P02G) | MCXNx4x_1P02G | Rev. 2.0 (2025-01-23) | 33 |
| Kinetis K64F/K63F/K24F (mask 1N83J) | Kinetis_K_1N83J | Rev. 1 (2017-09) | 34 |
| i.MX RT1060 (silicon A) | IMXRT1060CE_A | Rev. 1.3 (undated) | 22 |
| i.MX RT1060 (silicon B) | IMXRT1060CE_B | Rev. 1.1 (undated) | 20 |
| LPC1110/11/12/14 (SO20, TSSOP20/28, DIP28) | ES_LPC1110_11_12_14 | Rev. 2 (2013-01-16) | 5 |
| LPC1111/12/13/14/15 | ES_LPC111X | Rev. 6.1 (2024-01-15) | 6 |
| LPC1112LV/LPC1114LV | ES_LPC111XLV_LPC11XXLVUK | Rev. 2 (2013-01-17) | 1 |
| LPC1125/24 | ES_LPC1125 | Rev. 1 (2015-02-11) | 5 |
| LPC11Axx | ES_LPC11AXX | Rev. 2 (2013-01-15) | 4 |
| LPC11C12/14/22/24 | ES_LPC11CXX | Rev. 4.1 (2016-02-23) | 6 |
| LPC11D14 | ES_LPC11D14 | Rev. 2 (2013-01-17) | 5 |
| LPC11E11/12/13/14 | ES_LPC11E1X | Rev. 2 (2013-02-01) | 4 |
| LPC11E35/36/37 | ES_LPC11E3X | Rev. 1.2 (2014-09-17) | 3 |
| LPC11E67/68 | ES_LPC11E6X | Rev. 1.2 (2024-01-19) | 2 |
| LPC11U12/13/14 | ES_LPC11U1X | Rev. 3.1 (2013-09-30) | 8 |
| LPC11U23/24 | ES_LPC11U2X | Rev. 3.2 (2018-03-07) | 6 |
| LPC11U34/35/36/37 | ES_LPC11U3X | Rev. 3.2 (2018-03-07) | 6 |
| LPC11U66/67/68 | ES_LPC11U6X | Rev. 1.5 (2024-01-19) | 7 |
| LPC1224/25/26/27 | ES_LPC122X | Rev. 1.3 (2013-09-13) | 4 |
| LPC1311/13 | ES_LPC1311_13 | Rev. 2.2 (2013-09-13) | 4 |
| LPC1315/16/17/45/46/47 | ES_LPC131X_4X | Rev. 2.2 (2026-03-15) | 6 |
| LPC1342/43 | ES_LPC134X | Rev. 6.2 (2013-09-13) | 8 |
| LPC1549/48/47/19/18/17 | ES_LPC15XX | Rev. 2.4 (2018-03-07) | 7 |
| LPC1759/58/56/54/52/51 | ES_LPC175X | Rev. 8.7 (2022-01-11) | 20 |
| LPC408x/407x | ES_LPC407X_8X | Rev. 2.1 (2022-01-11) | 4 |
| LPC2141/42/44/46/48 | ES_LPC214X | Rev. 2.1 (2012-11-30) | 15 |
| LPC2378/88 | ES_LPC2378_88 | Rev. 6.1 (2012-07-01) | 25 |
| LPC2468 | ES_LPC2468 | Rev. 11.1 (2012-07-01) | 24 |
| LPC2138 | ES_LPC2138 | Rev. 2 (2011-03-01) | 19 |
| LPC3250 | ES_LPC3250 | Rev. 9 (2011-06-01) | 12 |
| LPC2377 | ES_LPC2377 | Rev. 6.1 (2012-07-01) | 10 |
| LPC2387 | ES_LPC2387 | Rev. 7.1 (2012-07-01) | 25 |
| LPC2458 | ES_LPC2458 | Rev. 6.1 (2012-07-01) | 9 |
| LPC2460 | ES_LPC2460 | Rev. 9.1 (2012-07-01) | 11 |
| LPC2420 | ES_LPC2420 | Rev. 7.1 (2012-07-01) | 8 |
| LPC3240 | ES_LPC3240 | Rev. 9 (2011-06-01) | 11 |
| LPC3230 | ES_LPC3230 | Rev. 9 (2011-06-01) | 11 |
| LPC2131 | ES_LPC2131 | Rev. 2 (2011-03-01) | 19 |
| LPC2136 | ES_LPC2136 | Rev. 2 (2011-03-01) | 19 |
| LPC2102 | ES_LPC2102 | Rev. 2 (2011-03-01) | 11 |
| LPC2103 | ES_LPC2103 | Rev. 2 (2011-03-01) | 11 |
| LPC2104, LPC2104/00 | ES_LPC2104_2104_00 | Version 2.0 (2009-03-12) | 10 |
| LPC2210 | ES_LPC2210 | Rev. 3 (2011-04-01) | 25 |
| LPC2220 | ES_LPC2220 | Rev. 2 (2011-04-01) | 7 |
| LPC2132 | ES_LPC2132 | Rev. 2 (2011-03-01) | 19 |
| LPC2114, LPC2124 | ES_LPC2114_24_00 | Rev. 3 (2011-04-01) | 24 |
| LPC2194 | ES_LPC2194_00 | Rev. 3 (2011-04-01) | 31 |
| LPC2364, LPC2366, LPC2368 | ES_LPC2364_66_68 | Rev. 9.1 (2012-07-01) | 23 |
| LPC2470, LPC2478 | ES_LPC2470_78 | Rev. 8.1 (2012-07-01) | 9 |
| LPC2109, LPC2119, LPC2129 | ES_LPC2109_19_29_00 | Rev. 3 (2011-04-01) | 31 |
| LPC2292, LPC2294 | ES_LPC2292_94_00 | Rev. 3 (2011-04-01) | 31 |
| LPC2212, LPC2214 | ES_LPC2212_14_00 | Rev. 3 (2011-04-01) | 24 |
| LPC3220 | ES_LPC3220 | Rev. 9 (2011-06-01) | 10 |
| LPC2365, LPC2367 | ES_LPC2365_67 | Rev. 6.1 (2012-07-01) | 10 |
| LPC2361 | ES_LPC2361 | Rev. 8.1 (2012-07-01) | 9 |
| LPC2362 | ES_LPC2362 | Rev. 7.1 (2012-07-01) | 10 |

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

## LPC18xx/LPC43xx flash-based, LPC436x and LPC43Sx0

- Errata sheets ES_LPC185X_3X_2X_1X_FLASH Rev. 6.8 and
  ES_LPC435X_3X_2X_1X_FLASH Rev. 6.8 (revision history "6.8 20190924", page
  footers "24 September 2019"), ES_LPC436X_FLASH Rev. 2.3 ("2.3 20190924")
  and ES_LPC43SX0 Rev. 1.8 ("1.8 20190920", footers "20 September 2019").
  Each read two or three times on nxp.com on 2026-12-15.
- Data is in `data/nxp/lpc18flash/`, `lpc43flash/`, `lpc436x/` and
  `lpc43sx0/`, apart from the flashless LPC18x0 and LPC43x0, whose parts
  (LPC1850, LPC4350, ...) do not overlap.
- The two LPC18xx/LPC43xx flash sheets have the same tables: section 3
  (Table 2, 21 functional problems) and section 4 (Table 3, IBAT.1). Table 1
  lists revisions `-` (initial, P20), `A` and `B`. No section names a fix;
  `fixed_in_revision` is the first later revision not listed (`A` for the
  eight `-`-only rows), null where the row runs to `B`. ISP.1 lists `-` only
  with boot ROM 11.2; the record keeps `-` as affected. The LPC435x sheet's
  section 3.15 heading prints USB_ROM.3; Table 2 says USBROM.3.
- LPC436x: 13 functional problems for revisions `A` (initial) and `B`; no
  fix is named. PMC.1 lists revision `-`, which this sheet's Table 1 does not
  have (its text speaks of "LPC43xx Rev '-'" parts). The record lists `A`
  and `B`, the safe reading, with `affected_silicon_revisions` unverified.
- LPC43Sx0: 23 functional problems and IBAT.1 for revisions `C`, `D` and
  `F`. OTP.2 is fixed in `D` (section 3.12); SRAM.1 lists `C` only (date
  codes up to 1315), so `fixed_in_revision` is `D`. The keywords name
  LPC43S70 parts, though the title names S50, S30 and S20 only; the records
  list all four.
- `part_numbers` are the base part numbers of each sheet's keywords. Entries
  about one package (EMC.1/EMC.2, RTC.1) or USB0 only (USB.1) cover all parts;
  the sections say so.
- Revision maps: field R of the last marking line, with the marking letter
  as `id_value`, as for LPC18x0 and LPC43x0. No register value is given.
- Peripheral classes follow LPC18x0/LPC43x0. EEPROM.2 is `flash` (there is
  no eeprom class). USB.2 names no controller and is `usb_otg`; USB.1 (USB0)
  is `usb_otg_hs`. AESROM is `rom`.

## LPC802, LPC81xM, LPC82x and LPC83x

- Errata sheets ES_LPC802 Rev. 1.5 (revision history "1.5 20190925", footers
  "25 September 2019"), ES_LPC81XM Rev. 3.2 ("3.2 20180403", footers "3 April
  2018"), ES_LPC82X Rev. 1.4 and ES_LPC83X Rev. 1.2. ES_LPC82X and ES_LPC83X
  print 13 April 2022 on the first page, in the footers and as "Date of
  release", but "20220104" in the revision history; the records use the
  printed release date, as for LPC804. Each read two or three times on
  nxp.com on 2026-12-15. ES_LPC82X is linked from NXP's LPC82x product page
  (`/docs/en/errata/ES_LPC82X.pdf`); it was read at the www.nxp.com address.
- Data is in `data/nxp/lpc802/`, `lpc81x/`, `lpc82x/` and `lpc83x/`.
- LPC802: DPD.1 (`0A`, `1A`, fixed in `1B` per section 3.1) and VDD.1 (AC/DC
  deviation; `0A` to `1C`, fixed in `1D` per section 4.1).
- LPC81xM: seven functional problems for `1A`, `2A` and `4C`;
  `fixed_in_revision` is `4C` where a row stops at `2A`. CMP.1 applies to
  the LPC810M021FN8 only, so its `part_numbers` list LPC810 alone; section
  3.1 says it is fixed on "revision C" (`4C`). Table 4 is empty although the
  contents list a heading 5.1 Note.1.
- LPC82x and LPC83x: functional problems for `1A` and `1B`; BOD.1 (errata
  note) has no revision column in Table 4 and section 5.1 says it is fixed on
  `1B`, so it lists `1A`. Table 2 names SYSOSC.2, while the heading of
  section 3.2 says SYSOSC.1; the records keep the table's id with
  `vendor_ref` unverified.
- The sheets tell revisions apart by the package marking only (field xR,
  boot code version and revision; on LPC81xM TSSOP16 parts the sheet says to
  read the boot code version with the ISP command instead). The revision
  maps have null id values and list `revisions` as unverified, as for LPC84x.
- Peripheral classes: DPD, PD, VDD and BOD are `power`, SYSOSC is `clock`,
  FLASHCFG is `flash`, UART is `usart`, CMP is `comparator`.

## LPC5410x, LPC5411x, LPC540xx, LPC54018JxM, LPC546xx and LPC51U68

- Errata sheets ES_LPC5410X Rev. 2.4 (19 January 2024), ES_LPC5411X Rev. 1.9
  (25 January 2024), ES_LPC540XX_LPC54S0XX Rev. 2.0 (25 January 2024),
  LPC54018JxM_LPC54S018JxM Rev. 1.3 (27 January 2024), ES_LPC546XX Rev. 2.4
  (25 January 2024) and ES_LPC51U68 Rev. 1.4 (11 June 2024). Each prints the
  date on the first page, in the footers, as "Date of release" and in its
  revision history (where NXP's product page lists a later upload date, the
  printed one is used). Each read two or three times on nxp.com on
  2026-12-15; the ES_LPC540XX_LPC54S0XX and LPC54018JxM_LPC54S018JxM
  addresses are the ones NXP's LPC540xx product page links.
- Data is in `data/nxp/lpc5410x/`, `lpc5411x/`, `lpc540xx/`, `lpc54018jxm/`,
  `lpc546xx/` and `lpc51u68/`. These newer sheets keep the revision history
  near the end and start section 1 on page 2.
- Revisions: LPC5410x `1B` and `1C`, LPC540xx `0A` (LPC540xx only) and `1B`,
  LPC54018JxM `1B` and `1C`, LPC546xx `1A`, LPC51U68 `0A`: field xR of the
  marking (boot code version and revision), so those maps have null id
  values and list `revisions` as unverified, as for LPC84x. LPC5411x has a
  single revision letter `A` (field R), used as the id value as for LPC18x0.
- LPC546xx and LPC51U68 print 'A' in every Table 2 row while Table 1 (and
  the LPC546xx Table 4) names the only revision `1A` or `0A`; with one
  revision both mean the same, and the records use the Table 1 name.
- Fixes: LPC5410x IRC.1 is fixed in revision C (`1C`, section 3.6); LPC540xx
  sections 3.1 to 3.3 and 3.7 to 3.9 say the next revision (`1B`) fixes the
  `0A`-only rows. Elsewhere `fixed_in_revision` is the first later revision
  not listed, null where the row runs to the last revision.
- Narrowed parts: LPC5410x IRC.1 is WLCSP49 only, so it lists the four UK49
  keyword parts. LPC540xx CONFIG.1 and PART_ID.1 affect LPC54S018JET180
  revision `1B` parts with date code 1812 only (their headings print
  LPC54S108JET180); they list that part and carry the tag `date-code`.
- Ids: LPC5411x and LPC51U68 print I2S.2 in Table 2 but "I2S.1" in the
  heading of section 3.6; the records keep I2S.2 with `vendor_ref`
  unverified. Where the table prints USB.ROM.x and the heading USB_ROM.x
  (LPC5411x USB_ROM.2, LPC540xx USB_ROM.1), the records use USB_ROM.x, the
  form of the other ids. LPC5411x VREFP.1 sits in Table 2 but its section is
  4.1. LPC546xx IAP EEPROM.1 keeps the space of the printed id.
- The LPC54018JxM parts (LPC54018J2M, ...) are a group of their own; a query
  for LPC54018J4MET180 matches it rather than the LPC540xx group's LPC54018,
  being the longer pattern.
- Peripheral classes: ISP, CRP, ROM and USB_ROM are `rom`; full-speed-only
  USB device controllers (LPC5411x, LPC51U68) are `usbd`; USB errata of the
  LPC540xx, LPC54018JxM and LPC546xx are `usb_otg_hs` where the sheet names
  high speed and `usb_otg` otherwise; Frequency, IRC and PLL are `clock`;
  POWER_API and VREFP are `power`; OTP is `efuse`; IOCON is `gpio`; SHA is
  `crypto`; CONFIG and PART_ID are `system`; IAP EEPROM is `flash`.

## LPC55S0x, LPC55S1x, LPC55S2x, LPC55S3x and LPC553x

- Errata sheets LPC55S0x_LPC550x_ES Rev. 1.7 and LPC55S1x_LPC551x_ES Rev. 2.0
  (19 December 2023; revision history "20231219"), LPC55S2x_LPC552x_ES Rev.
  2.6 (25 July 2024), LPC55S3x_ES Rev. 1.1 (18 July 2024) and LPC553x_ES
  Rev. 1.7 (13 October 2025), each date as printed on the first page, in the
  footers and as "Date of release". Each read two or three times on
  www.nxp.com on 2026-12-15. The first three are under
  `/docs/en/nxp/errata/`, as LPC55S6x. LPC55S3x_ES and LPC553x_ES turned up
  in searches only on nxp.com.cn and nxp.jp, but NXP's LPC553x/S3x product
  page links them at `https://www.nxp.com/docs/en/errata/`, which is the
  address read and cited.
- Data is in `data/nxp/lpc55s0x/`, `lpc55s1x/`, `lpc55s2x/`, `lpc55s3x/` and
  `lpc553x/`, apart from `lpc55/` (LPC55S6x), whose pattern `LPC55S6x` none
  of these parts match.
- None of the sheets has a device revision table: section 1 says what the
  marking field xR denotes (A on LPC55S0x and LPC55S1x, 1B on LPC55S2x and
  LPC55S3x, 0A or 1B on LPC553x). LPC55S2x (ROM.2, and ADC.1's text) and
  LPC55S3x (CDOG.1) also name 0A in the tables, so their maps list 0A and
  1B. No register value is given: the maps have null id values and list
  `revisions` as unverified, as for LPC55S6x.
- LPC55S2x ADC.1: Table 1 lists 1B only, section 3.1 says 0A and 1B. The
  record lists both (the safe reading) with `affected_silicon_revisions`
  unverified.
- No section names a silicon fix. LPC553x ADC.1 and CRP.1 list 0A only, so
  `fixed_in_revision` is 1B, the next revision; elsewhere it is null.
  LPC55S2x ROM.3 is fixed by ROM bootloader T1.1.4 (from date code 1935),
  not a silicon revision. The PLL.1 entries point to an SDK clock driver
  workaround.
- LPC55S2x ISP.1, ROM.5, ROM.10 and ROM.11 (errata notes) apply from or to
  some date codes only (tag `date-code`); all of 1B is listed as affected,
  as for LPC55S6x ROM.10 to ROM.12.
- PUF SRAM.1 concerns the secure LPC55S0x and LPC55S1x parts only (sections
  3.5 and 3.11), so those records list LPC55S06/LPC55S04 and
  LPC55S16/LPC55S14.
- `part_numbers` are the base parts of each sheet's keywords.
- Peripheral classes follow LPC55S6x: ROM, ISP and CRP are `rom`,
  VBAT_DCDC and WAKEIO are `power`, CAN-FD is `can`, PUF SRAM and PKC are
  `crypto`, PLL is `clock`, DM-AP (debug mailbox) is `debug`, I3C is `i3c`,
  CDOG (code watchdog) is `watchdog`, ADC is `adc`. USB entries that name
  high-speed host or device mode are `usb_otg_hs`; USB.2 (rate adjustment
  with hubs) is `usb_otg`.
- `page` is the contents-list page, as for the other LPC sheets above.

## Page numbers of these sheets

For the LPC18xx/LPC43xx flash, LPC436x, LPC43Sx0, LPC80x to LPC83x and
LPC54xxx/LPC51U68 and LPC55xx sheets above, `page` is the number the sheet's own
contents list gives for the section, the printed page number counted from
the cover page. Footer numbers read through a text extract of these PDFs
came out one higher than the contents list for every section, which cannot
be right: in ES_LPC802 (7 pages) that would put the legal section on page 7,
where the contents list sits. The contents list is used instead.

## MCX A

- Mask set errata MCXA174VLL_0P25N Rev. 1.1: the first page, page footers
  and "Date of release" print 29 April 2026; the revision history gives only
  "4/2026". Read twice on 2026-12-13.
- Mask set errata MCXA156VLL_0P29K Rev. 3.0: the first page and "Date of
  release" print 11 November 2026; the revision history gives only
  "11/2026". Read on 2026-12-15 from the PDF the maintainer supplied, because
  www.nxp.com did not serve it here. Rev. 3.0 replaced Rev. 2.0 (2025-11-24):
  it drops ERR052748, adds ERR052403, ERR052438 and ERR052558, revises
  ERR051588 and lists 29 products instead of 17. NXP's product page marks the
  sheet "Account Required" and the old /docs/en/errata/ path answers 404, so
  the records cite NXP's download link
  (https://www.nxp.com/webapp/Download?colCode=MCXA156VLL_0P29K) and
  sources/nxp.yaml marks it `account_required`: the weekly file check lists it
  as not fetched, and a person compares a signed-in download with its sha256.
- Data is in `data/nxp/mcxa/` (family `mcxa`), one errata file and one
  revision map per mask set. The only revision is the mask set; neither sheet
  says how to read it, so id values are null and `revisions` and `id_source`
  are unverified, as for i.MX RT1170. No erratum names a fix.
- `part_numbers` are the products listed under each mask set (8 and 29).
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
- 2026-12-15: NXP no longer serves `MCXNx4x_1P02G.pdf` (HTTP 404). The MCX
  N product page now lists the mask 1P02G errata as `MCXN_1P02G`, served only
  to a signed-in account, and a mask 4P02G sheet (`MCXN_4P02G`). The
  maintainer decided to keep the records on Rev. 2.0 for now:
  `sources/nxp.yaml` marks the entry `not_available_since`, so the weekly
  file and link checks list it as not checked instead of failing. Update the
  records when a copy of `MCXN_1P02G` is read; mask 4P02G records are not
  planned.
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

## LPC11xx (LPC1110 to LPC11Cxx)

- Errata sheets ES_LPC1110_11_12_14 Rev. 2 ("2 20130116"), ES_LPC111X
  Rev. 6.1 ("6.1 20240115"), ES_LPC111XLV_LPC11XXLVUK Rev. 2 ("2 20130117"),
  ES_LPC1125 Rev. 1 ("1 20150211"), ES_LPC11AXX Rev. 2 ("2 20130115") and
  ES_LPC11CXX Rev. 4.1 ("4.1 20160223"): the dates are the revision history
  rows, which match the first pages. Each read twice on nxp.com on
  2026-12-15. Data is in `data/nxp/lpc1110/`, `lpc111x/`, `lpc111xlv/`,
  `lpc112x/`, `lpc11axx/` and `lpc11cxx/`, one family per sheet.
- Sections 3 (functional problems) and 5 (errata notes); no sheet lists an
  AC/DC deviation. `page` is the page footer where the section starts.
- Revisions: field R, the last letter of the last marking line, as on
  LPC176x; the revision maps keep that letter as `id_value`, like LPC176x.
  The rows list revision letters, not a "fixed" column; `fixed_in_revision`
  is the first later revision a row does not list (LPC11Axx Note.2, 'A' only,
  is fixed in 'B'), null elsewhere.
- Part numbers: ES_LPC1110_11_12_14 covers small packages of LPC1111/12/14
  that ES_LPC111X does not (keywords FDH20, FD20, FDH28, FN28), so those are
  kept whole and the LPC111x revision map excludes them, and the LV parts of
  ES_LPC111XLV_LPC11XXLVUK. LPC1110FD20, the only LPC1110, is kept as
  `LPC1110`. Elsewhere `part_numbers` are the base part numbers of the
  document keywords.
- ES_LPC111X: Table 2 points VDD.1 to section 3.3, its heading is 3.4 (cited).
  VDD.1 does not apply to the LPC1100XL parts and ROM.1 applies to them only;
  the XL parts share the base part numbers, so the records keep all parts and
  carry the tags `not-lpc1100xl` and `lpc1100xl-only`.
- ES_LPC111XLV_LPC11XXLVUK: the revision field and Table 1 ('A') cover the
  LPC111xLV parts only. The LPC11xxLVUK parts (LPC1101LVUK, LPC1102LVUK) have
  no revision in the sheet and are not covered.
- ES_LPC1125 (document id printed as ES_LPC112x): Table 4 says n/a, but
  section 5.1 holds Note.1. Its record lists 'A', the only revision, with
  `affected_silicon_revisions` unverified.
- Peripheral classes: VDD, DPD and UVLO entries are `power`, ROM.1 and
  LPC11Axx Note.2 (boot ROM power profiles) `rom`, Note.1 (pin glitch at
  power-up) `gpio`.

## LPC11D14, LPC11E1x, LPC11E3x, LPC11E6x, LPC11U1x and LPC11U2x

- Errata sheets ES_LPC11D14 Rev. 2 ("2 20130117"), ES_LPC11E1X Rev. 2
  ("2 20130201"), ES_LPC11E3X Rev. 1.2 ("1.2 20140917"), ES_LPC11E6X
  Rev. 1.2 ("v. 1.2, 19 January 2024"), ES_LPC11U1X Rev. 3.1
  ("3.1 20130930") and ES_LPC11U2X Rev. 3.2 ("3.2 20180307"): the dates are
  the revision history rows, which match the first pages. Each read twice on
  nxp.com on 2026-12-15. Data is in `data/nxp/lpc11d14/`, `lpc11e1x/`,
  `lpc11e3x/`, `lpc11e6x/`, `lpc11u1x/` and `lpc11u2x/`.
- Sections 3 (functional problems) and 5 (errata notes); no sheet lists an
  AC/DC deviation, and LPC11E6x has no errata notes. `page` is the page
  footer where the section starts.
- Revisions: field R of the date-code line of the marking, kept as
  `id_value` as for LPC11xx. LPC11D14, LPC11E1x and LPC11U2x start at 'B'.
  LPC11U1x has 'A' and 'B': IRC.1, USART.1, USART.2 and USB.1 list 'A' only
  and are fixed in 'B'. The other sheets have one revision and no fix.
- `part_numbers` are the base part numbers of the document keywords.
  LPC11E1x Note.2 is about LPC11E14/401 parts up to a date code: its record
  lists LPC11E14 and has the tag `date-code`.
- ES_LPC11U2X Table 2 prints USB.ROM.3; its heading and revision history say
  USB_ROM.3, which `vendor_ref` uses.
- Peripheral classes: IRC is `clock`, USART and UART `usart`, USB `usb_otg`
  (as for LPC176x), ROM.1 and the USB_ROM entries (drivers in ROM) `rom`,
  LPC11U1x Note.2 (UART ISP entry pins) `rom`, LPC11E1x Note.2 (an SRAM range)
  `ram`, VDD.1 `power`, Note.1 (pin glitch at power-up) `gpio`.

## LPC11U3x, LPC11U6x, LPC122x, LPC1311/13, LPC131x/4x and LPC134x

- Errata sheets ES_LPC11U3X Rev. 3.2 ("3.2 20180307"), ES_LPC11U6X Rev. 1.5
  ("v. 1.5, 19 January 2024"), ES_LPC122X Rev. 1.3 ("1.3 20130913"),
  ES_LPC1311_13 Rev. 2.2 ("2.2 20130913"), ES_LPC131X_4X Rev. 2.2
  ("ES_LPC131X_4Xv.2.2 20260315"; the product page says 30 March 2026) and
  ES_LPC134X Rev. 6.2 ("6.2 20130913"): the dates are the revision history
  rows, which match the first pages. Each read twice on nxp.com on
  2026-12-15. Data is in `data/nxp/lpc11u3x/`, `lpc11u6x/`, `lpc122x/`,
  `lpc1311/`, `lpc131x4x/` and `lpc134x/`.
- Sections 3 (functional problems) and 5 (errata notes); no sheet lists an
  AC/DC deviation. LPC11U6x, LPC122x and LPC1311/13 have no errata notes.
  `page` is the page footer where the section starts.
- Revisions: field R of the marking (the last line on LPC11U3x and LPC122x,
  the date-code line on LPC11U6x, the third line on the LPC13xx parts), kept
  as `id_value`. LPC1311/13 has 'A' and 'B' (ADC.1 lists 'A' only and is
  fixed in 'B'); LPC131x/4x has 'B' only; the others 'A' only.
- `part_numbers` are the base part numbers of the document keywords.
  LPC131x/4x USB_ROM.1 lists LPC1345/46/47 only (Table 2 footnote and
  section 3.3).
- ES_LPC11U3X Table 2 prints USB.ROM.3; its heading and revision history say
  USB_ROM.3, which `vendor_ref` uses.
- The LPC1311/01 and LPC1313/01 parts have their own sheet (ES_LPC131X_01,
  not covered, see below); a query for them finds the LPC1311/13 data.
- Peripheral classes: the USB_ROM entries, ROM.1, ISP.1, ISP.2 and CRP.1
  (code read protection) are `rom`, USB.1 and LPC134x Note.1 (supply range
  for USB) `usb_otg`, UART.1 `usart`, RTC.1 `rtc`, VDD.1 `power`, Note.1 (pin
  glitch at power-up) `gpio`.

## LPC15xx, LPC175x and LPC407x/8x

- Errata sheets ES_LPC15XX Rev. 2.4 ("2.4 20180307"), ES_LPC175X Rev. 8.7
  ("8.7 20220111"; the product page says 27 January 2022) and ES_LPC407X_8X
  Rev. 2.1 ("2.1 20220111"): the dates are the revision history rows, which
  match the first pages. Each read twice on nxp.com on 2026-12-15. Data is
  in `data/nxp/lpc15xx/`, `lpc175x/` and `lpc407x8x/`.
- LPC15xx: Table 2 (seven functional problems); Tables 3 and 4 are empty.
  The revision history writes "USB ROM.1/2"; the table and headings write
  USB_ROM.1/2, which `vendor_ref` uses. One revision, 'A'.
- LPC175x: as LPC176x. Table 2 (17 functional problems) and Table 4 (three
  errata notes); revisions `-`, `A` and `C`, field R of the third marking
  line. `fixed_in_revision` is the first later revision a row does not list.
  The footnotes narrow `part_numbers`: Ethernet.1 and Ethernet.2 LPC1758
  only, I2S.1 LPC1756/58/59, USB.1 LPC1754/56/58/59, Note.1 LPC1751 only
  (date codes before 1013, tag `date-code`).
- LPC407x/8x: Table 2 (three functional problems) and Table 4 (one note);
  one revision, `-` (P20), from the last character of the last marking line.
  `part_numbers` are the base part numbers of the 14 keyword part numbers.
- Peripheral classes: as LPC176x for LPC175x (Note.1, code read protection,
  is `rom`); I2C_ROM.1 and USB_ROM entries `rom`, DPD.1 and IBAT.1 `power`,
  RTC.1 `rtc`, UART.1 `usart`, USB.1 `usb_otg`, ETHERNET.1 `ethernet`, Note.1
  (pin glitch at power-up) `gpio`.

## LPC214x, LPC2378/88, LPC2468, LPC2138 and LPC3250 (ARM7/ARM9)

- Errata sheets ES_LPC214X Rev. 2.1 ("2.1 20121130"; first page, footers and
  "Date of release" 30 November 2012), ES_LPC2378_88 Rev. 6.1 and ES_LPC2468
  Rev. 11.1 (both "20120701", 1 July 2012), ES_LPC2138 Rev. 2 ("2 20110301",
  1 March 2011) and ES_LPC3250 Rev. 9 ("9 20110601", 1 June 2011). Where the
  product page lists another date (5 December 2012 for ES_LPC214X, 16 March
  2011 for ES_LPC2138) the printed one is used. Each read twice on
  www.nxp.com on 2026-12-15; the addresses are the ones NXP's product pages
  (LPC2144, LPC2138) or a search on nxp.com list.
- Data is in `data/nxp/lpc214x/`, `lpc2378/` (LPC2378 and LPC2388),
  `lpc2468/`, `lpc2138/` and `lpc3250/`. Sections 3 (functional problems),
  4 (AC/DC deviations) and 5 (errata notes; LPC3250 has none). `page` is the
  page the contents list gives for the section.
- Revisions: field R of the marking (the last line on LPC214x, LPC2138 and
  LPC3250, the third line on LPC2378/88 and LPC2468), kept as `id_value` as
  for LPC176x: `-` (P20), `A`, `B`, `C` on LPC214x; `-`, `A`, `B`, `D` on
  LPC2378/88 and LPC2468; `-` to `D` on LPC2138; `-` and `A` on LPC3250. No
  register value is given (the LPC2468 Ethernet.1 section reads an Ethernet
  MAC module id to tell `-` from later parts; the map does not use it).
- The tables list revision identifiers, not a "fixed" column.
  `fixed_in_revision` is the first later revision a row does not list, null
  where the row runs to the last revision. The fixes the sections name match
  that (ESD.1 from `A` on LPC214x, from `C` on LPC2138). LPC2138 Power
  Down.1 lists `A` only, so it is fixed in `B`. LPC2378/88 and LPC2468 Note.2
  list `D` only (code timing of that revision's memory accelerator).
- ES_LPC214X and ES_LPC2138 print the note ids as "Note 1" in Table 4 and
  "Note.1" in the section headings; `vendor_ref` uses Note.1, as elsewhere.
- Narrowed parts: LPC214x Note.2 is LPC2144 only (date codes up to 0547, tag
  `date-code`); LPC2378/88 USB.4 (host controller) is LPC2388 only.
- ES_LPC2138 names the LPC2138 only; the LPC2138/01 parts have their own
  sheet (see below). ES_LPC3250 names LPC3250FET296 and LPC3250FET296/01: its
  Table 1 says revision `A` parts with and without /01 are the same and that
  `-` does not apply to /01 parts, so the records list `LPC3250`.
- Peripheral classes: Core is `core`; MAM (flash accelerator) and Flash are
  `flash`; SPI and SSP `spi`; DC/DC, Deep power-down, Power Down, BOD and
  VBAT `power`; EMC and LPC3250 NOR.1 `fsmc`; DDR `ddr`; INT `interrupt`;
  HSUART and UART `usart`; MCPWM and PWM `pwm`; PLL `clock`; SRAM `ram`; WDT
  `watchdog`; the LPC214x USB (device only) `usbd`, the LPC2378/88, LPC2468
  and LPC3250 USB entries `usb_otg` (as for LPC176x). The ESD entries (RTCX1
  or Reset_N pin) are `system` with the tag `esd`. Notes about a pin (P0.31
  at reset, input current above VDD(I/O)) are `gpio`, LPC214x Note.2 (ADC1)
  `adc`, LPC2138 Note.1 (battery current with the RTC) `rtc`, the revision
  `D` memory accelerator note `flash`.

## LPC2377, LPC2387, LPC2458, LPC2460, LPC2420, LPC3240 and LPC3230

- Errata sheets ES_LPC2377 Rev. 6.1, ES_LPC2387 Rev. 7.1, ES_LPC2458 Rev. 6.1,
  ES_LPC2460 Rev. 9.1 and ES_LPC2420 Rev. 7.1 (each "20120701", 1 July 2012
  on the first page, in the footers and as "Date of release"; the product
  pages of the LPC2377, LPC2420 and LPC2460 list 23 or 24 July 2012, and the
  printed date is used), ES_LPC3240 and ES_LPC3230 Rev. 9
  ("20110601", 1 June 2011). Each read twice on www.nxp.com on 2026-12-15;
  the addresses are the ones NXP's product pages (LPC2377, LPC2420, LPC2460,
  LPC3240) or an nxp.com search list.
- Data is in `data/nxp/lpc2377/`, `lpc2387/`, `lpc2458/`, `lpc2460/`,
  `lpc2420/`, `lpc3240/` and `lpc3230/`, one family per sheet, with the
  conventions of the LPC2378/88, LPC2468 and LPC3250 section above (field R
  letter as `id_value`, contents-list pages, first later revision not listed
  as `fixed_in_revision`).
- Revisions (Table 1): LPC2377 `A`, `B`, `D` (no `-` and no `C`); LPC2387
  `-`, `A`, `B`, `D`; LPC2458 `B`, `D`; LPC2460 `B`, `C`, `D`; LPC2420 `C`,
  `D`; LPC3240 and LPC3230 `-` and `A` (the /01 parts are revision `A`, as
  for LPC3250).
- Tables 3 of ES_LPC2377 and ES_LPC2458 say n/a. ES_LPC2460 and ES_LPC2420
  list IRC.1 (revision `C` only, so fixed in `D` by the rule above) and IRC.2
  (revision `D` parts with date codes up to 0949, tag `date-code`).
- ES_LPC2387 Note.2 (which USB controller a part has, by date code) lists
  `B` only and has the tag `date-code`; Note.3 and the other sheets' Note.2
  list `D` only (the revision `D` memory accelerator).
- ES_LPC3230 has LCD.1 and no Ethernet.1; ES_LPC3240 has Ethernet.1 and no
  LCD.1. Both have no errata notes table.
- Peripheral classes are those of the section above; IRC is `clock`, and
  ES_LPC2387 Note.2 is `usb_otg`.

## LPC2131, LPC2136, LPC2102, LPC2103, LPC2104, LPC2210 and LPC2220

- Errata sheets ES_LPC2131, ES_LPC2136, ES_LPC2102 and ES_LPC2103 Rev. 2
  ("20110301", 1 March 2011), ES_LPC2210 Rev. 3 and ES_LPC2220 Rev. 2
  ("20110401", 1 April 2011; the product pages say 5 May 2011, and the
  printed date is used), each date as printed on the first page, in the
  footers and as "Date of release", and ES_LPC2104_2104_00 (document release
  Version 2.0, "2009 March 12" on the first page, in the footers and in its
  revision history). Each read twice on www.nxp.com on 2026-12-15; the
  addresses are the ones NXP's product pages (LPC2136, LPC2210, LPC2220) or
  an nxp.com search list.
- Data is in `data/nxp/lpc2131/`, `lpc2136/`, `lpc2102/`, `lpc2103/`,
  `lpc2104/`, `lpc2210/` and `lpc2220/`, with the conventions of the LPC214x
  and LPC2138 section above.
- ES_LPC2131 and ES_LPC2136 have the tables of ES_LPC2138 (14 + 2 + 3
  entries, revisions `-` to `D`). Their section 3.6 heading spells out BOD.1
  as "Brown-out Detection(BOD).1"; `vendor_ref` keeps the table's BOD.1.
- ES_LPC2102 and ES_LPC2103: 9 functional problems and two AC/DC deviations
  (ESD.1, VBAT.1) for `-`, `A` and `B`; Table 4 says n/a. Vdd.1 (supply to
  the core) and VBAT.1 are `power`, I2C1.1 is `i2c`.
- ES_LPC2104_2104_00 is an older-format sheet with no section numbers, so
  `source.section` is the erratum id (as for i.MX RT1170) and `page` the
  printed page its detail starts on. It covers the LPC2104 and LPC2104/00
  parts, both listed as `LPC2104` (a part number cannot hold /00). Revisions
  `A` to `E` from field R of the last marking line. Reset.1 says it is fixed
  from `D` on, which matches the rule; IAP.1 (`A` to `C`) does not affect
  parts from date code 0426 on (tag `date-code`). Ipu.1 (port pin pull-up
  current) is `gpio`, VPBDIV `clock`, Reset `reset`, IAP `flash`.
- ES_LPC2210: revisions `A` and `B` (Table 1 calls `A` the first). Reset.1
  lists `A` only, so `fixed_in_revision` is `B`; its text says the fix comes
  with the LPC2210/01 parts (see below). EXTINT is `exti`, CAP.1 and Timer0.1
  `timer`, VIH.1 `gpio`, V3.1 (I/O supply leakage) `power`, AINx.1 `adc`,
  Note.1 (a pin during reset) `gpio`.
- ES_LPC2220: revisions `-`, `B` and `C` (no `A`); Table 3 says n/a.
- ES_LPC2104_2104_00, ES_LPC2210 and ES_LPC2220 print CORE.1 (and Timer.1)
  in the tables but Core.1 (and TIMER.1) in the headings; `vendor_ref` keeps
  the table's form.

## LPC2132, LPC2114/24, LPC2194, LPC2364/66/68 and LPC2470/78

- Errata sheets ES_LPC2132 Rev. 2 ("20110301", 1 March 2011; the product
  page says 15 March 2011), ES_LPC2114_24_00 and ES_LPC2194_00 Rev. 3
  ("20110401", 1 April 2011; the product pages say 5 May 2011),
  ES_LPC2364_66_68 Rev. 9.1 and ES_LPC2470_78 Rev. 8.1 ("20120701", 1 July
  2012; the product pages say 23 July 2012), each date as printed on the
  first page, in the footers and as "Date of release"; the printed date is
  used. Each read twice on www.nxp.com on 2026-12-15; the addresses are the
  ones NXP's product pages (LPC2132FBD64, LPC2114FBD64, LPC2194HBD64,
  LPC2368FBD100, LPC2478FBD208) list.
- Data is in `data/nxp/lpc2132/`, `lpc2114/`, `lpc2194/`, `lpc2364/` and
  `lpc2470/`, with the conventions of the sections above.
- ES_LPC2132 has the tables of ES_LPC2131 and ES_LPC2138.
- ES_LPC2114_24_00 (LPC2114, LPC2124 and their /00 parts) and ES_LPC2194_00
  (LPC2194 and LPC2194/00): the /00 parts share the sheet with the plain
  parts and are listed under the base number, as for LPC2104. Revisions `A`
  and `B` from the last marking line. Reset.1 lists `A` only and its section
  says it is fixed from `B` on. IAP.1 does not affect parts from date code
  0425 (LPC2114/24) or 0424 (LPC2194) on (tag `date-code`). ES_LPC2194_00
  adds CAN.1 to CAN.7 (`can`). Note.1 (a pin during reset) is `gpio`; the
  other classes are those of LPC2210, and CORE.1 and Timer.1 keep the
  table's form.
- ES_LPC2364_66_68: the tables of ES_LPC2387 without USB.4 and the USB note
  (20 + 1 + 2 entries, revisions `-`, `A`, `B`, `D`); no row is limited to
  one of the three parts.
- ES_LPC2470_78: revisions `C` and `D` (5 + 2 + 2 entries). IRC.1 lists `C`
  only, so it is fixed in `D` by the rule; IRC.2 lists `D` parts with date
  codes up to 0949 (tag `date-code`), as for LPC2460 and LPC2420.

## LPC2109/19/29 and LPC2292/94

- Errata sheets ES_LPC2109_19_29_00 and ES_LPC2292_94_00, Rev. 3
  ("20110401", 1 April 2011, as printed on the first page and as "Date of
  release"; the product pages say 3 May 2011 and 5 May 2011, and the printed
  date is used). Each read twice on www.nxp.com on 2026-12-15; the addresses
  are the ones NXP's product pages (LPC2129FBD64, LPC2294HBD144) list.
- Data is in `data/nxp/lpc2109/` and `lpc2292/`, with the tables and
  conventions of ES_LPC2194_00 (27 + 3 + 1 entries, revisions `A` and `B`,
  CAN.1 to CAN.7 `can`, Reset.1 fixed from `B` on, Note.1 on the TD1 pin
  `gpio`).
- ES_LPC2109_19_29_00 names the LPC2119 and LPC2129 with and without /00,
  and the LPC2109 only as LPC2109/00; the three are listed as LPC2109,
  LPC2119 and LPC2129. IAP.1 does not affect LPC2119 parts from date code
  0423 or LPC2129 parts from 0425 on (tag `date-code`); ES_LPC2292_94_00
  gives 0424.
- The /01 sheets ES_LPC2109_19_29_01 and ES_LPC2292_94_01 have the /01
  problem (see below).

## LPC2212/14, LPC3220, LPC2365/67, LPC2361 and LPC2362

- Errata sheets ES_LPC2212_14_00 Rev. 3 ("20110401", 1 April 2011; the
  product page says 5 May 2011), ES_LPC3220 Rev. 9 ("20110601", 1 June 2011;
  the product page says 7 June 2011), ES_LPC2365_67 Rev. 6.1, ES_LPC2361
  Rev. 8.1 and ES_LPC2362 Rev. 7.1 ("20120701", 1 July 2012; the product
  pages say 24, 23 and 24 July 2012), each date as printed on the first page
  and as "Date of release"; the printed date is used. Each read twice on
  www.nxp.com on 2026-12-15; the addresses are the ones NXP's product pages
  (LPC2212FBD144, LPC3220FET296, LPC2365FBD100, LPC2361FBD100) list.
- Data is in `data/nxp/lpc2212/`, `lpc3220/`, `lpc2365/`, `lpc2361/` and
  `lpc2362/`, with the conventions of the sections above.
- ES_LPC2212_14_00 has the tables of ES_LPC2114_24_00 (20 + 3 + 1 entries,
  revisions `A` and `B`, IAP.1 date code 0424, Reset.1 fixed from `B` on);
  the /00 parts are listed under LPC2212 and LPC2214. ES_LPC2212_14_01 (not
  read) has the /01 problem and is left out.
- ES_LPC3220 has the tables of ES_LPC3240 without Ethernet.1 (9 + 1 entries,
  revisions `-` and `A`); its /01 parts are revision `A` and are listed
  under LPC3220, as for LPC3250.
- ES_LPC2365_67 has the tables of ES_LPC2377 (revisions `A`, `B` and `D`,
  no `-`). ES_LPC2361 and ES_LPC2362 list revisions `B` and `D`; CAN.1,
  Deep power-down.1 and VBAT.1 list `B` only. Table 3 says n/a in all three.

## Not covered

- i.MX RT1050 (IMXRT1050CE Rev. 3), RT1024 (IMXRT1024CE Rev. 2), RT1020
  (IMXRT1020CE Rev. 3) and RT1015 (IMXRT1015CE Rev. 3) print only a month and
  year; RT1010 (IMXRT1010CE Rev. 1) and RT1160 (Rev. 1.1) only a copyright
  year. Since schema v0.4 they can be added (P2, not done yet).
- KL25Z: the mask set errata KINETIS_L_2N97F (dated 23 JUL 2013) names only
  "KINETIS_L" and no part, and no NXP page found ties KL25Z to a mask set.
- MCXA153/152/143/142 (MCXA153VLH_0P07H Rev. 1.0): dated "3/2024" only.
- LPC1102 (ES_LPC1102 Rev. 2.2, 2012-01-18; ADC.1, ADC.2, VDD.1, Note.1): the
  sheet names no device revision (its marking has a date code only), and a
  record needs a revision of its revision map. Left out rather than invent
  one; it needs a schema rule for sheets without revisions.
- LPC1311/01 and LPC1313/01 (ES_LPC131X_01 Rev. 2.2, 2013-09-13; ADC.1,
  I2C.1, VDD.1, revision B): the parts differ from LPC1311 and LPC1313 only
  by the /01 suffix, which a part number here cannot hold (letters, digits,
  `_` and `-` only), so the records could not be told apart from those of
  ES_LPC1311_13. Left out.
- LPC2138/01 (ES_LPC2138_01 Rev. 2.1, 1 May 2012 per its title page as a
  search lists it; not read further): the same /01 problem; its records
  could not be told apart from those of ES_LPC2138. Left out.
- ES_LPC2131_01, ES_LPC2132_01, ES_LPC2136_01, ES_LPC2210_01,
  ES_LPC2114_24_01, ES_LPC2194_01, ES_LPC2109_19_29_01 and ES_LPC2292_94_01
  (not read; by their names and NXP's listings, sheets for /01 parts): the
  same /01 problem; the plain LPC2131, LPC2132, LPC2136, LPC2210, LPC2114,
  LPC2124, LPC2194, LPC2119, LPC2129, LPC2292 and LPC2294 sheets are in the
  data, and records for the /01 parts under the base number would claim
  those parts. Left out.
- LPC29xx (ES_LPC2921_23_25 Version 4.0, 2009-04-09; ES_LPC2939 Version
  3.0, 2009-04-09): the initial device revision has a blank identifier in
  field R (the second is '0'), which no revision name here can hold without
  inventing one; the entries also depend on date codes. Left out, like
  LPC1102, until a schema rule covers it. ES_LPC2917_01 and ES_LPC2919_01
  (the /01 problem) were not read; for ES_LPC2930 no NXP page or search
  result gave an address, so it was not read either.
- Other NXP families.
