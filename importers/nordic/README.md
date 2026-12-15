# Nordic Semiconductor data

`data/nordic/nrf52/` is written by hand from Nordic's errata documents on
docs.nordicsemi.com. There is no importer script yet: the documents are web
pages, one per anomaly, and this project's sandbox reaches them only through a
web fetch.

`nordic_freshness.py` reads each cited document's front page
(`.../err_840.html`) and compares its anomaly links (`anomaly_840_NN.html`)
with the records: an anomaly the page lists that no record of the chip has, or
a record whose anomaly the page no longer lists, is reported. The front page
has no version number, so a new version that only changes an anomaly's text
is not seen. It writes nothing. The `nordic-freshness.yml` workflow runs it on
demand only: docs.nordicsemi.com answered GitHub's runners with HTTP 403 on
the first run, so there is no weekly schedule. Offline: `python
importers/nordic/nordic_freshness.py --only nRF52840-Rev3-Errata --html
nRF52840-Rev3-Errata=err_840.html` with a saved copy of the page.

Engineering-sample errata are not covered for any chip. Nordic also publishes
errata for engineering samples of the nRF52810, nRF52811, nRF52820, nRF52832,
nRF52833, nRF52840, nRF5340, nRF54L15, nRF54LM20A, nRF54LM20B, nRF54LS05A/B,
nRF54LV10A, nRF9151, nRF9160 and nRF9161; the nRF54LS05A/B and nRF54LV10A have
only engineering-sample errata so far, so they are not in the data.

## nRF52840

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QIAA-Cx0, CKAA-Cx0 | nRF52840 Revision 1 Errata | v2.0 (2026-05-11) |
| 2 | QIAA-Dx0, CKAA-Dx0 | nRF52840 Revision 2 Errata | v1.8 (2026-05-11) |
| 3 | QFAA-Fx0, QIAA-Fx0, CKAA-Fx0 | nRF52840 Revision 3 Errata | v1.4 (2026-05-11) |

- Each record cites the newest document that lists the anomaly and links its
  anomaly page (`.../errata_nrf52840_rev3/.../anomaly_840_NN.html`).
  `vendor_ref` and `source.section` are "Anomaly NN".
- Nordic's documents have no document number. `source.document_id` is our own
  label, `nRF52840-RevN-Errata`, built from the document title.
- Revision 3 lists 59 anomalies, all inherited from revision 2, which lists the
  same 59. Revision 1 lists those and 192, 197, 201 and 202; they are recorded
  as fixed in revision 2.
- Anomalies 166, 171, 187, 199 and 279 apply to QIAA and CKAA only; their
  records list `nRF52840-QIAA` and `nRF52840-CKAA`. A query for plain
  "nRF52840" keeps them; a query for "nRF52840-QFAA" leaves them out.
- The revision is the first letter of the build code (`id_encoding:
  build_code_letter`, SCHEMA_PROPOSALS P14). The errata documents give the
  build codes; FICR `INFO.PART` and `INFO.VARIANT` come from the Product
  Specification, so the revision map marks `device_id` and `id_source` as
  unverified.
- Not covered: engineering samples (Engineering A to D) and the configuration
  entries of the revision 3 document (249 and 254).
- Nordic's nrfx MDK (`nrf52_erratas.h`) was used only to cross-check which
  anomalies exist. Its revision checks read FICR words that the Product
  Specification does not document, so no revision value comes from it.

## nRF52832

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QFAA-Bx0, CIAA-Bx0, QFAB-Bx0, CHAA-Bx0 | nRF52832 Revision 1 Errata | v2.7 (2026-05-11) |
| 2 | QFAA-Ex0, QFAB-Ex0, CIAA-Ex0, QFAA-EA0, CIAA-EA0 | nRF52832 Revision 2 Errata | v2.0 (2026-05-11) |
| 3 | QFAA-Gx0, QFAB-Gx0, CIAA-Gx0 | nRF52832 Revision 3 Errata | v1.4 (2026-05-11) |

- Record ids start with `nordic-nrf52-832-`, so they never clash with the
  nRF52840 ids. `source.document_id` is `nRF52832-RevN-Errata`.
- Revisions 2 and 3 list the same 68 anomalies. Revision 1 lists 72: those
  without 182, plus 102, 106, 107, 163 and 181, which are recorded as fixed in
  revision 2. Anomaly 182 (revisions 2 and 3) says the fixes for 102, 106 and
  107 take effect only after a register bit is set.
- Where an nRF52832 anomaly page says the same as the nRF52840 page with the
  same number, the record reuses the nRF52840 summary; every such pair was
  read side by side. The others, and 192, 201 and 252 where the pages differ,
  have their own text.
- Anomaly 91 applies to CIAA only, 138 to QFAA and QFAB, 163 to QFAB only.
- The revision 1 document names build code CHAA-Bx0 in its introduction, but
  none of the anomaly pages we read lists it, so the data says nothing specific
  about CHAA.
- Build codes such as `EA0` (a letter in the second place) are read by
  `build_code_letter` too.
- Not covered: engineering samples and the configuration entry of the
  revision 3 document (249).

## nRF52833

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QIAA-Ax0, CJAA-Ax0, QDAA-Ax0 | nRF52833 Revision 1 Errata | v1.6 (2026-05-11) |
| 2 | QIAA-Bx0, QDAA-Bx0, CJAA-Bx0 | nRF52833 Revision 2 Errata | v1.4 (2026-05-11) |

- Both documents list the same 42 anomalies, and revision 2 marks each one as
  inherited from revision 1. Every record cites the revision 2 document and
  affects revisions "1" and "2". Ids start with `nordic-nrf52-833-`.
- Where the nRF52833 anomaly page says the same as the nRF52840 page with the
  same number, the record reuses the nRF52840 summary; every such pair was read
  side by side. 223, 225, 251, 258, 263, 267, 268 and 271 have their own text
  (225 has two more temperature bands than nRF52840's 153).
- Not covered: engineering samples and the configuration entries of the
  revision 2 document (249, 255).

## nRF52820

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 2 | QDAA-C00 | nRF52820 Revision 2 Errata | v1.5 (2026-05-11) |
| 3 | QDAA-Dx0, CFAA-Dx0 | nRF52820 Revision 3 Errata | v1.4 (2026-05-11) |

- Both documents list the same 29 anomalies, and revision 3 marks each one as
  inherited from revision 2. Every record cites the revision 3 document and
  affects revisions "2" and "3". Ids start with `nordic-nrf52-820-`.
- Records reuse the nRF52840 or nRF52833 summary with the same number where the
  nRF52820 page says the same; every such pair was read side by side. 265
  (UICR PSELRESET, under the new peripheral name `uicr`), 269 and 272 have
  their own text; 269 and 272 name Product Specification v1.4/v1.5 rather than
  the nRF52833 versions.
- Not covered: engineering samples and the configuration entries of the
  revision 3 document (249, 256).

## nRF52811

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QFAA-Ax0, QCAA-Ax0, CAAA-Ax0 | nRF52811 Revision 1 Errata | v1.7 (2026-05-11) |
| 2 | QFAA-Bxx, QCAA-Bxx, CAAA-Bxx | nRF52811 Revision 2 Errata | v1.4 (2026-05-11) |

- Both documents list the same 44 anomalies, and revision 2 marks each one as
  inherited from revision 1. Every record cites the revision 2 document and
  affects revisions "1" and "2". Ids start with `nordic-nrf52-811-`.
- Records reuse the nRF52840, nRF52832 or nRF52833 summary with the same number
  where the nRF52811 page says the same; every such pair was read side by side.
  217 (RAM calibration), 232 (802.15.4 disable time, filed under FICR in the
  document, `radio` here) and 273 have their own text.
- Nordic's compatibility matrix gives engineering revision A the build code
  AA0, which reads as revision 1. Engineering samples are not covered, nor are
  the configuration entries of the revision 2 document (249, 257).

## nRF52810

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | CAAA-Ax0, QFAA-Bx0, QCAA-Cx0 | nRF52810 Revision 1 Errata | v2.0 (2026-05-11) |
| 2 | QFAA-Dx0, QCAA-Dx0, CAAA-Dx0 | nRF52810 Revision 2 Errata | v1.7 (2026-05-11) |
| 3 | QFAA-Exx, QCAA-Exx, CAAA-Exx | nRF52810 Revision 3 Errata | v1.3 (2026-05-11) |

- Revision 1 uses a different build-code letter for each package, so its map
  entry lists `other_id_values` (SCHEMA_PROPOSALS P15).
- The revision 2 and 3 documents list the same 35 anomalies (revision 3 marks
  them all inherited from revision 2); those records cite revision 3 and
  affect revisions "1" to "3". 150, 192 and 201 are only in the revision 1
  document; they cite it, affect "1" and are fixed in "2". Ids start with
  `nordic-nrf52-810-`.
- Every record reuses the nRF52840 or nRF52832 summary with the same number,
  after reading both pages; 192 and 201 name S112 v6.0.0 in `handled_by`.
- Engineering revision A (build codes AA0, BB0, CB0) is not covered and reads
  as revision 1. The configuration entry of the revision 3 document (249) is
  not covered.

## nRF52805

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | CAAA-A00, CAAA-Ax0 | nRF52805 Revision 1 Errata | v1.5 (2026-05-11) |
| 2 | CAAA-Bxx | nRF52805 Revision 2 Errata | v1.3 (2026-05-11) |

- Both documents list the same 31 anomalies, and revision 2 marks every one as
  inherited from revision 1. The records cite revision 2 and affect "1" and
  "2". Ids start with `nordic-nrf52-805-`.
- Records reuse the nRF52840, nRF52832 or nRF52811 summary with the same
  number, after reading both pages; 217 (RAM calibration) reuses the nRF52811
  text.
- Nordic's compatibility matrix lists both revisions as production and no
  engineering samples. The configuration entry of the revision 2 document
  (249) is not covered.

## nRF5340

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QKAA-D00, CLAA-D00 | nRF5340 Revision 1 Errata | v1.9 (2024-03-15) |

- The files are in `data/nordic/nrf53/` (family `nrf53`). Ids start with
  `nordic-nrf53-`; `source.document_id` is `nRF5340-Rev1-Errata`, and each
  record links its anomaly page (`.../errata_nrf5340_rev1/.../anomaly_340_NN.html`).
- The document lists 41 anomalies and no configuration entries. Every record
  affects revision "1" and has no fix: no nRF5340 Revision 2 errata document
  was found on docs.nordicsemi.com, and the compatibility matrix's IC revision
  overview lists revision 1 as the only production revision.
- The date is the v1.9 row of the document's revision history page
  (`err_340_changelog.html`); the nRF5340 document was not re-dated with the
  nRF52 documents in 2026.
- The pages of anomalies 6, 43, 44, 47, 55, 65, 70, 71, 75, 76, 87, 99, 112,
  113, 117, 119, 121 and 122, all marked as inherited from Engineering D, say
  they apply to build code QKAA-D00, and the "New and inherited anomalies"
  page gives the same build code, so these records list `nRF5340-QKAA`
  (checked 2026-12-13; until then they listed plain `nRF5340` with
  `part_numbers` unverified). A query for `nRF5340-CLAA` leaves them out and
  says so in a note; a query for plain `nRF5340` keeps them.
  154 and 162 (WLCSP dimensions) name CLAA-D00 only and list `nRF5340-CLAA`.
- Each anomaly page names its domains (application, network). Where only one
  is named, the record's first trigger condition says so.
- Records are written fresh from the nRF5340 pages; the anomaly numbers are
  the nRF5340 document's own and do not match nRF52 numbers.
- DPPI (76) is filed under `system` and the WLCSP package anomalies (154, 162)
  under `system` with tags, since the peripheral vocabulary has no DPPI or
  package name. CTRL-AP (122) is `debug`, REGULATORS `power`, DEVICE (165) and
  CPU (168) `core`.
- The revision map takes the build codes from the errata document. Where the
  build code appears on the package and in FICR comes from the Product
  Specification, which was not read, so `id_source` is unverified and no
  `device_id` is given. Engineering D (build code DB0) shares the letter D with
  revision 1; engineering samples (Engineering A and D) are not covered.

## Updating

Open each document's revision history page, compare the anomaly list with the
records (the tests/core/test_nordic_*.py files hold the expected numbers) and read
every new or changed anomaly page. Summaries must stay in our own words.

## nRF54L15

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QFAA-B00, CAAA-B00 | nRF54L15 Revision 1 Errata | v1.1 (2026-05-12) |
| 2 | QFAA-C00, CAAA-C00, QDAA-C00, QGAA-C00 | nRF54L15 Revision 2 Errata | v1.1 (2026-05-12) |

- Data is in `data/nordic/nrf54l/` (family `nrf54l`). Ids start with
  `nordic-nrf54l-`; `source.document_id` is `nRF54L15-RevN-Errata`. Anomaly
  pages are named `anomaly_l15_NN.html` and the front page `err_l15.html`.
- Revision 2 lists 35 anomalies and marks every one as inherited from
  revision 1; those records cite revision 2 and affect "1" and "2". Revision 1
  lists the same 35 plus 31 (System ON sleep current) and 33 (radiated
  emissions from P1.09 to P1.12), which the revision 2 document lists as fixed;
  they cite revision 1, affect "1" and are fixed in "2".
- Revision 1 lists anomaly 33 for build code CAAA-B00 only, without saying
  that QFAA is unaffected, so its record stays on `nRF54L15` with
  `part_numbers` in `unverified_fields`.
- Anomalies 16, 17 and 18 concern the VPR processor; their trigger conditions
  say so. 16 and 30 name nRF Connect SDK releases in `handled_by`.
- The revision map reads the revision from the build code letter (B for
  revision 1, C for revision 2). No Product Specification was read, so it has
  no `device_id` and `id_source` is unverified. Engineering B (build codes BA0
  and BB0) is not covered and reads as revision 1.
- Not covered: engineering samples and the configuration entry of both
  documents (56, RADIO regulatory limits with an external FEM or PA).
- nRF54L10 and nRF54L05 have errata documents of their own (revisions 1 and 2
  each, `errata_nrf54l10_revN`, `errata_nrf54l05_revN`); each has its own
  section below.

## nRF54L10

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QFAA-A00 | nRF54L10 Revision 1 Errata | v1.1 (2026-05-12) |
| 2 | QGAA-B00, QDAA-B00, QFAA-B00 | nRF54L10 Revision 2 Errata | v1.1 (2026-05-12) |

- Data is in `data/nordic/nrf54l/errata-nrf54l10.yaml` and
  `revisions-nrf54l10.yaml` (family `nrf54l`). Ids start with
  `nordic-nrf54l-l10-` so that they stay distinct from the nRF54L15 ids;
  `source.document_id` is `nRF54L10-RevN-Errata`. Anomaly pages are named
  `anomaly_l10_NN.html` and the front page `err_l10.html`; dates come from
  `err_l10_changelog.html` (both v1.1 rows read 12.05.2026).
- Revision 2 lists 35 anomalies, the same numbers as the nRF54L15 revision 2
  document, and marks every one as inherited from revision 1; those records
  cite revision 2 and affect "1" and "2". Revision 1 lists the same 35 plus 31
  (System ON sleep current), which the revision 2 document lists as fixed; it
  cites revision 1, affects "1" and is fixed in "2". The nRF54L15's anomaly 33
  is not in either nRF54L10 document.
- Revision 2 lists anomaly 103 for build code QFAA-B00 only, without saying
  that QGAA or QDAA is unaffected, so its record stays on `nRF54L10` with
  `part_numbers` in `unverified_fields`.
- All 36 records reuse the wording of the nRF54L15 record with the same
  number, after reading the nRF54L10 and nRF54L15 pages side by side; they
  said the same thing, including every register address and value. Only the
  build-code note on 103 is new.
- The revision map reads the revision from the build code letter: A for
  revision 1 and B for revision 2, one letter earlier than on the nRF54L15.
  The compatibility matrix page agrees but shows no version or date, so the
  map cites the revision 2 errata. No Product Specification was read, so it
  has no `device_id` and `id_source` is unverified.
- Not covered: the configuration entry of both documents (56, RADIO
  regulatory limits with an external FEM or PA), and anomaly 32 (regulator
  trims), which the revision 1 revision history records as added in v0.8 but
  which the current documents no longer list or link. Neither document names
  engineering samples.

## nRF54L05

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | QFAA-A00 | nRF54L05 Revision 1 Errata | v1.1 (2026-05-12) |
| 2 | QDAA-B00, QFAA-B00, QGAA-B00 | nRF54L05 Revision 2 Errata | v1.1 (2026-05-12) |

- Data is in `data/nordic/nrf54l/` (`errata-nrf54l05.yaml`,
  `revisions-nrf54l05.yaml`; family `nrf54l`). Ids start with
  `nordic-nrf54l-l05-`; `source.document_id` is `nRF54L05-RevN-Errata`.
  Anomaly pages are named `anomaly_l05_NN.html` and the front page
  `err_l05.html`. Versions and dates are the newest rows of each document's
  revision history page (`err_l05_changelog.html`).
- The build-code letters differ from the nRF54L15: A00 is revision 1 and B00
  revision 2 (the nRF54L15 uses B00 and C00). The revision map reads the
  revision from that letter; no Product Specification was read, so it has no
  `device_id` and `id_source` is unverified.
- Revision 2 lists 35 anomalies and marks every one as inherited from
  revision 1; those records cite revision 2 and affect "1" and "2". Revision 1
  lists the same 35 plus 31 (System ON sleep current), which the revision 2
  document lists as fixed; it cites revision 1, affects "1" and is fixed in
  "2". The nRF54L15's anomaly 33 is not in either nRF54L05 document.
- Revision 2 lists anomaly 103 for build code QFAA-B00 only, without saying
  that QDAA or QGAA is unaffected, so its record stays on `nRF54L05` with
  `part_numbers` in `unverified_fields`.
- Every record reuses the wording of the nRF54L15 record with the same number,
  after reading the nRF54L05 and nRF54L15 pages side by side (revision 2 pages
  for the 35, revision 1 pages for 31); the pages differ only in their build
  codes. 103 adds its build-code note. Register addresses and values (6, 8,
  25, 31, 37, 49) were read twice from the nRF54L05 pages.
- Not covered: the configuration entry of both documents (56, RADIO
  regulatory limits with an external FEM or PA), and anomaly 32 (regulator
  trims), which the revision 1 revision history lists as added in v0.8 but
  which neither document lists today and whose page could not be opened.
  Neither document names engineering samples.

## nRF54LM20A

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | PAAA-B00 | nRF54LM20A Revision 1 Errata | v1.0 (2026-05-12) |

- Data is in `data/nordic/nrf54l/` (`errata-nrf54lm20a.yaml`,
  `revisions-nrf54lm20a.yaml`; family `nrf54l`). Ids start with
  `nordic-nrf54l-lm20a-`; `source.document_id` is `nRF54LM20A-Rev1-Errata`.
  Anomaly pages are named `anomaly_20a_NN.html` and the front page
  `err_20a.html`; the date is the v1.0 row of `err_20a_changelog.html`
  (12.05.2026).
- The document lists 20 anomalies, all inherited from Engineering B. No later
  revision has an errata document, so every record affects "1" and none is
  fixed.
- 18 anomalies have the same number as an nRF54L15 anomaly. Their pages were
  read side by side with the nRF54L15 pages and say the same thing, including
  the register addresses and values of 8, 20, 26, 37, 47 and 49, so they reuse
  the nRF54L15 wording. 69 (SPIM STOPPED event with RXDELAY) and 104 (analog
  pins shorted during power-on reset) are new.
- The revision map reads the revision from the build code letter (B for
  revision 1). No Product Specification was read, so it has no `device_id` and
  `id_source` is unverified.
- Not covered: engineering samples (Engineering B). The nRF54LM20B has its own
  errata document; see the next section.

## nRF54LM20B

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | PAAA-B00 | nRF54LM20B Revision 1 Errata | v1.0 (2026-05-12) |

- Data is in `data/nordic/nrf54l/` (`errata-nrf54lm20b.yaml`,
  `revisions-nrf54lm20b.yaml`; family `nrf54l`). Ids start with
  `nordic-nrf54l-lm20b-`; `source.document_id` is `nRF54LM20B-Rev1-Errata`.
  Anomaly pages are named `anomaly_20b_NN.html` and the front page
  `err_20b.html`; the date is the v1.0 row of `err_20b_changelog.html`
  (12.05.2026).
- The document lists the same 20 anomalies as the nRF54LM20A document, all
  inherited from Engineering B. Every page was read side by side with the
  nRF54LM20A page of the same number and says the same thing, including the
  register addresses, values and pins, so the records reuse the nRF54LM20A
  wording. None is fixed.
- The build code is the same as the nRF54LM20A's (`PAAA-B00`), so a query
  needs the part number. The revision map reads revision 1 from letter B; no
  Product Specification was read, so it has no `device_id` and `id_source` is
  unverified.
- Not covered: engineering samples (Engineering B).

## nRF9161

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | LACA-A0A | nRF9161 Revision 1 Errata | v1.0 (2024-02-20) |

- The files are in `data/nordic/nrf91/` (family `nrf91`). Ids start with
  `nordic-nrf91-161-`; `source.document_id` is `nRF9161-Rev1-Errata`, and each
  record links its anomaly page (`.../errata_nrf9161_rev1/.../anomaly_161_NN.html`).
- The document lists 18 anomalies, all inherited from Engineering A and all
  for LACA-A0A ("New and inherited anomalies" page), and has no configuration
  entries. The date is the only row of its revision history page
  (`err_161_changelog.html`). Read 2026-12-13.
- Anomalies 1 (I2S), 9 (SAADC) and 31 (LFXO) write registers that the pages
  give by address only; the steps copy the addresses.
- DPPI (33) is filed under `system`, REGULATORS (15) under `power`, LFXO (26,
  31) under `clock`.
- Not covered: engineering samples (Engineering A).

## nRF9151

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | LACA-A0A | nRF9151 Revision 1 Errata | v1.0 (2024-09-04) |
| 2 | LACA-A1A | nRF9151 Revision 2 Errata | v1.0 (2025-07-01) |

- The files are in `data/nordic/nrf91/`. Ids start with `nordic-nrf91-151-`;
  `source.document_id` is `nRF9151-Rev2-Errata`, and each record links its
  anomaly page (`.../errata_nrf9151_rev2/.../anomaly_151_NN.html`).
- The Revision 1 document lists the same 18 anomalies as the nRF9161
  document, all inherited from Engineering B and all for LACA-A0A, and the
  anomaly pages read the same, so the summaries match the nRF9161 records.
- The Revision 2 document lists the same 18 anomalies again, all marked as
  inherited from Revision 1 and all for LACA-A1A ("New and inherited
  anomalies" page), and has no configurations section. Every Revision 2
  anomaly page was read against the record (read 2026-12-15): symptoms,
  conditions, workarounds, register addresses and MDK versions are unchanged,
  so the summaries stay. Following the nRF52 convention, every record now
  cites the Revision 2 document and affects revisions "1" and "2"; none is
  fixed and none is new.
- Dates are the v1.0 rows of each document's revision history page
  (`err_151_changelog.html`); Revision 2 reads 01.07.2025.
- Both build codes have letter A (SCHEMA_PROPOSALS.md P19), as on the
  nRF9160: the revision map lists the full markings as aliases, and the bare
  letter is refused as naming both revisions. LACA-A0A is also the nRF9161's
  build code; the revision maps are told apart by part number.
- Not covered: engineering samples (Engineering B); the nRF9131 has no errata
  document in this data.

## nRF9160

| Revision | Build codes | Document | Version (date) |
| --- | --- | --- | --- |
| 1 | SICA-B0A | nRF9160 Revision 1 Errata | v1.3 (2020-03-03) |
| 2 | SICA-B1A, SIBA-B1A, SIAA-B1A | nRF9160 Revision 2 Errata | v1.0 (2020-09-21) |

- The files are in `data/nordic/nrf91/`. Ids start with `nordic-nrf91-160-`.
- The Revision 2 document lists 17 anomalies, all inherited from Revision 1;
  their records cite it (`nRF9160-Rev2-Errata`, `.../errata_nrf9160_rev2/.../anomaly_160_NN.html`)
  and name revisions 1 and 2. Anomaly 27 (CryptoCell TRNG) is on the Revision
  2 "Fixed anomalies" page; its record cites the Revision 1 document
  (`nRF9160-Rev1-Errata`) with `fixed_in_revision: "2"`.
- Dates are the latest rows of each document's revision history page
  (`err_160_changelog.html`). Read 2026-12-13.
- Both revisions have build-code letter B (SCHEMA_PROPOSALS.md P19). The
  revision map lists the full markings as aliases; the letter alone names both
  revisions, and the tools ask for the revision name.
- Anomaly 7 (KMU) differs from the nRF9161 text: the nRF9160 pages give only a
  DSB between the two reads.
- Not covered: engineering samples.
