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
requests. Offline: `python importers/st/st_freshness.py --text ES0182=es0182.txt`
with the `pdftotext -layout` output.

## Status for STM32F405/407 (ES0182)

- `data/st/stm32f4/revisions-stm32f405-407.yaml` comes from ES0182 Rev 19
  (17 July 2026), Table 2. Revisions A, Z, 1, 2 and Y have REV_ID values;
  revisions 4, 5 and 6 are listed with 0x101F, but which marking reads which
  value could not be confirmed from the extracted text, so their values are
  null and marked unverified.
- `data/st/stm32f4/errata-es0182.yaml` holds all 91 limitations of ES0182
  Rev 19, Table 3, written section by section from the PDF.
- Cross-check on 2026-12-13 against the text of ES0182 Rev 19 as fetched from
  st.com: every record's section is in Table 3 and every Table 3 row has a
  record; `affected_silicon_revisions` match the columns that are not `-`, and
  `workaround.status` matches the table letter (A available, P partial,
  N none). The REV_ID pairing of revisions 4, 5 and 6 is still open: the
  extracted text lists `4`, `5`, `0x101F`, `6` on separate lines, which does
  not show whether the three share that value.
