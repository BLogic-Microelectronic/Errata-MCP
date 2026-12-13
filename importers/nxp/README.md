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
`tests/query/test_nxp_lpc176x_data.py`.

| Chips | Document | Revision (date) | Records |
| --- | --- | --- | --- |
| LPC55S6x | ES_LPC55S6x | Rev. 2.8 (2023-12-19) | 35 |
| i.MX RT1170 (silicon A) | IMXRT1170ACE | Rev. 1.6 (2024-10-24) | 31 |
| LPC1769/68/67/66/65/64/63 | ES_LPC176X | Rev. 10.6 (2022-01-11) | 18 |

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

## Not covered

- i.MX RT1060: its two errata sheets (IMXRT1060CE_A Rev. 1.3 and
  IMXRT1060CE_B Rev. 1.1) print no release date, only a copyright year, so
  they cannot be cited with a full date.
- Other NXP families.
