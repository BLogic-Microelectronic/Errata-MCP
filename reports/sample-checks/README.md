# Sample checks

Each file here is one round of random sample checks: records picked per source
document and read against that document by a person or an agent. The CI
cross-check compares only the summary tables; a sample check also reads the
title, the summary, the trigger conditions and the workaround steps.

    # pick one record from each of 10 documents added since a date
    uv run python importers/sample_check.py pick --since 2026-12-14 --docs 10 \
        --seed 20261215 --checked-on 2026-12-15 -o reports/sample-checks/2026-12-15.yaml
    # after filling every verdict (match or mismatch) and note
    uv run python importers/sample_check.py summary reports/sample-checks/2026-12-15.yaml

    # 60 records from one manufacturer: 4 from each of 15 random data files
    uv run python importers/sample_check.py pick --vendor st --docs 15 --per-doc 4 \
        --seed 2026121560 --checked-on 2026-12-15 -o reports/sample-checks/2026-12-15-st.yaml

A verdict is `match`, `mismatch` or `unverifiable`. `unverifiable` means the
document as read could not settle a checked value, for example a summary table
whose columns were lost in the text copy; it needs a note and counts as
neither a match nor a mismatch.

`tests/core/test_sample_checks.py` fails when a verdict is missing, a mismatch
or an unverifiable entry has no note, or a record marked `match` changed after it was checked. A
mismatch stays in its report as the record of what was found; fix the record
in its own pull request.

| Round | Records | Match | Mismatch | Unverifiable |
|---|---|---|---|---|
| 2026-12-15 | 10 from 10 documents added since 2026-12-14 | 9 | 1 (TI CPU31 workaround status; the 26 CPU31 records were fixed the same day) | 0 |
| 2026-12-15-st | 60 ST records, 4 from each of 15 random data files | 60 | 0 | 0 |
| 2026-12-15-ti | 60 TI records, 4 from each of 15 random data files | 60 (4 first left unverifiable, then settled by the table checks below) | 0 | 0 |

### What the 60-record rounds show

Each entry compares the affected silicon revisions, the fixed revision, the
title, the workaround status and the number of workaround steps with the
errata sheet, read through a text copy of the vendor's PDF.

- **ST:** 60 of 60 match. With no mismatch in 60, the error rate for these
  fields is below about 5% at 95% confidence (rule of three, 3/60). The
  records come from 15 documents, four from each, so the bound is somewhat
  optimistic for the whole set of 122 ST documents.
- **TI:** 60 of 60 match (bound about 5%). Four MSP430 entries were first
  left unverifiable: their erratum affects only some of the document's
  revisions, and the text copy does not keep which column each check mark is
  in. They were then settled against the table layout, as below.
- **TI revision tables:** on 2026-12-15, 729 of the 8,041 TI records had a partial
  revision list or a fixed revision. All of them are checked on every CI run
  against their PDF's summary table read with its layout
  (`importers/source_tables.py`, `pdftotext -layout` and
  `importers/ti/ti_table.py`); the run on 2026-12-15 found all 188 TI
  documents matching. For MSP430 (624 of the 729) there is a second,
  independent reading: 606 records are pinned to TI's HTML tables in
  `tests/query/test_ti_msp430_sheets_data.py`, and the 18 from SLAZ314 to a
  column-by-column reading of its layout text in
  `tests/query/test_ti_msp430f5529_data.py`. Both readings agree on every
  MSP430 record, so none was corrected. Of the other 105 (Tiva, C2000,
  Hercules, MSPM0), 12 MSPM0 records keep their revisions marked unverified,
  as they were when added, so the table check only prints a note for them.
- **Wording, not an error:** where an ST table says N (no workaround) but the
  text still gives advice, such as "avoid toggling PC13", the ST records keep
  the status `none` and leave the advice out of the steps, while the TI records
  for "Workaround: None" followed by advice keep the advice as a step (status
  `partial` or `available`). Both follow their document; the two styles could
  be brought together later.
