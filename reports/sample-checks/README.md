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
| 2026-12-15-ti | 60 TI records, 4 from each of 15 random data files | 56 | 0 | 4 (MSP430 summary matrices with one to seven marks, whose columns the text copy loses) |

### What the 60-record rounds show

Each entry compares the affected silicon revisions, the fixed revision, the
title, the workaround status and the number of workaround steps with the
errata sheet, read through a text copy of the vendor's PDF.

- **ST:** 60 of 60 match. With no mismatch in 60, the error rate for these
  fields is below about 5% at 95% confidence (rule of three, 3/60). The
  records come from 15 documents, four from each, so the bound is somewhat
  optimistic for the whole set of 122 ST documents.
- **TI:** 56 of the 56 that could be checked match (bound about 5.4%). The 4
  unverifiable entries are all MSP430 records whose erratum affects only some
  of the document's revisions: the summary matrix marks them with fewer check
  marks than columns, and the text copy does not keep which column each mark
  is in. 729 of the 8,041 TI records have such a partial revision list or a
  fixed revision; that group needs a check against the PDF's table layout
  itself, not a text copy.
- **Wording, not an error:** where an ST table says N (no workaround) but the
  text still gives advice, such as "avoid toggling PC13", the ST records keep
  the status `none` and leave the advice out of the steps, while the TI records
  for "Workaround: None" followed by advice keep the advice as a step (status
  `partial` or `available`). Both follow their document; the two styles could
  be brought together later.
