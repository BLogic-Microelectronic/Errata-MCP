# Nordic Semiconductor data

`data/nordic/nrf52/` is written by hand from Nordic's errata documents on
docs.nordicsemi.com. There is no importer script yet: the documents are web
pages, one per anomaly, and this project's sandbox reaches them only through a
web fetch.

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

## Updating

Open each document's revision history page, compare the anomaly list with the
records (tests/core/test_nordic_data.py holds the expected numbers) and read
every new or changed anomaly page. Summaries must stay in our own words.
