# Raspberry Pi importer notes

Raspberry Pi publishes no separate errata documents: the errata are an
appendix of each chip's datasheet. The datasheets are licensed CC BY-ND 4.0,
so the records are reference-only (schema v0.3, SCHEMA_PROPOSALS.md P18):
erratum id, affected and fixing revisions, our peripheral class and the
appendix section, with no summary or workaround.

There is no importer script. The records were written by hand from the
datasheet text, and `tests/query/test_raspberrypi_rp2040_data.py` checks them
against the list below.

| Chip | Document | Release (build date) | Errata |
| --- | --- | --- | --- |
| RP2040 | RP2040 Datasheet (RP-008371-DS), Appendix B | Release 13 (2026-11-19) | RP2040-E1 to E16 |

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
