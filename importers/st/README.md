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

## Status for STM32F405/407 (ES0182)

- `data/st/stm32f4/revisions-stm32f405-407.yaml` comes from ES0182 Rev 19
  (17 July 2026), Table 2. Revisions A, Z, 1, 2 and Y have REV_ID values;
  revisions 4, 5 and 6 are listed with 0x101F, but which marking reads which
  value could not be confirmed from the extracted text, so their values are
  null and marked unverified.
- No errata records yet: they need the PDF itself, read section by section.
