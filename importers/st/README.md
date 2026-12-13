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
erratum sections added or removed, by number. It writes nothing. The
`st-freshness.yml` workflow runs it every Monday and on demand, not on pull
requests. Offline: `python importers/st/st_freshness.py --only ES0182 --text ES0182=es0182.txt`
with the `pdftotext -layout` output; `--only` limits the check to the named sheets.

## Status for STM32F405/407 (ES0182)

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
