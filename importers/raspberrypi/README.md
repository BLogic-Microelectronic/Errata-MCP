# Raspberry Pi importer notes

Raspberry Pi publishes no separate errata documents: the errata are an
appendix of each chip's datasheet. The datasheets are licensed CC BY-ND 4.0,
so the records are reference-only (schema v0.3, SCHEMA_PROPOSALS.md P18):
erratum id, affected and fixing revisions, our peripheral class and the
appendix section, with no summary or workaround.

There is no importer script. The records were written by hand from the
datasheet text, and `tests/query/test_raspberrypi_rp2040_data.py` and
`tests/query/test_raspberrypi_rp2350_data.py` check them against the lists
below.

| Chip | Document | Release (build date) | Errata |
| --- | --- | --- | --- |
| RP2040 | RP2040 Datasheet (RP-008371-DS), Appendix B | Release 13 (2026-11-19) | RP2040-E1 to E16 |
| RP2350, RP2354 | RP2350 Datasheet (RP-008373-DS), Appendix D | Release 9 (2026-11-19) | RP2350-E1 to E31 |

## RP2040

- Source link: `https://pip.raspberrypi.com/documents/RP-008371-DS`, the
  datasheet link on Raspberry Pi's microcontroller documentation page. The
  release and build date are from the colophon; Appendix D.1 is dated
  19 November 2026. Build version 4c5ccacb2c2f. Read 2026-12-13 from a copy
  the maintainer supplied.
- Revisions: section 2.8 says bootrom versions 1, 2 and 3 correspond to
  silicon revisions B0, B1 and B2, and Table 164 puts the version byte at
  0x00000013. Appendix B names them RP2040B0, RP2040B1, RP2040B2; section
  5.1.3 says the package marking `RP2-B2` means revision B2.
- `fixed_in_revision` is B2 for RP2040-E2, E5 and E6 ("Fixed by" names
  RP2040B2 or its bootrom); all other entries are fixed by documentation or
  software, or not fixed, so it is null.
- Peripheral classes: Bootrom is `rom`, XIP Flash is `qspi`, USB is
  `usb_otg`, RP2040-E6 (digital inputs on ADC pins) is `gpio`.
- Freshness: no automatic check. The datasheet's release history (Appendix D)
  says when errata are added (E15 in March 2023).

## RP2350

- Source link: `https://pip.raspberrypi.com/documents/RP-008373-DS`, the
  datasheet link on Raspberry Pi's microcontroller documentation page. The
  release and build date are from the colophon; Appendix E.1 is dated
  19 November 2026. Build version f6dffdf503a8. Read 2026-12-13 from a copy
  the maintainer supplied.
- Parts: the datasheet covers RP2350A, RP2350B, RP2354A and RP2354B; A is the
  QFN-60 package, B the QFN-80. RP2350-E3 names the QFN-60 package only, so
  its record lists RP2350A and RP2354A.
- Revisions (Appendix C): A2 is `CHIP_ID.REVISION` 0x2; A3 and A4 are both
  0x3 and differ in the bootrom version byte at 0x00000013 (0x3, 0x4; Table
  464). The map uses `CHIP_ID.REVISION`, so 0x3 alone is ambiguous and the
  tools ask for the stepping. Section 14.4 gives the package part number as
  `RP2350`, package letter, package revision `0` and stepping; those
  markings are aliases. No marking is given for the RP2354.
- `fixed_in_revision` is the stepping in each entry's "Fixed by" row (A3, A3
  bootrom, A4 bootrom); entries fixed only by documentation or software, or
  not fixed, have null. RP2350-E12 is mitigated on A3 but still lists A3 and
  A4 as affected, so it stays open.
- Peripheral classes: ACCESSCTRL, Bus Fabric and SIO are `system`, Bootrom is
  `rom`, Hazard3 and RCP are `core`, OTP is `efuse`, the XIP cache is `cache`,
  USB is `usb_otg`.
- Freshness: no automatic check. Appendix E (documentation release history)
  says when errata are added.
