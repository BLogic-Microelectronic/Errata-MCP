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

    # 60 records from one manufacturer: one from each of 60 random documents
    uv run python importers/sample_check.py pick --vendor st --docs 60 --per-doc 1 \
        --seed 2026121660 --checked-on 2026-12-16 -o reports/sample-checks/2026-12-16-st.yaml
    # print the section of each entry still without a verdict (CI does this too)
    uv run python importers/sample_check.py excerpt --pdf-dir .cache/source-pdfs --fetch \
        reports/sample-checks/2026-12-16-st.yaml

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
| 2026-12-16-st | 60 ST records, one from each of 60 random documents (seed 2026121660) | 60 | 0 | 0 |
| 2026-12-16-ti | 60 TI records, one from each of 60 random documents (seed 2026121660) | 60 | 0 | 0 |
| 2026-12-18-msp430 | 60 MSP430 records, one from each of 60 random MSP430 documents (seed 2026121860) | 57 | 3 (one PMM11 summary, two CPU22 workarounds; shared by 332 records, fixed in #408) | 0 |
| 2026-12-18-nordic | 60 Nordic records spread over all 23 Nordic source documents, 1 to 3 each (seed 2026121861) | 58 (22 with a revision the page does not settle; see below) | 2 (two workaround steps, shared by 10 records and fixed in #406) | 0 |

### What the 60-record rounds show

Each entry compares the affected silicon revisions, the fixed revision, the
title, the workaround status and the number of workaround steps with the
errata sheet, read through a text copy of the vendor's PDF.

- **Clustered rounds (2026-12-15):** 60 of 60 ST and 60 of 60 TI records
  matched, but each round took four records from each of only 15 documents.
  Records from one document were written in the same way, often in the same
  session, so they are not independent, and those rounds give no usable error
  bound for the documents they did not sample. The 5% bound once stated for them is
  withdrawn.
- **Independent rounds (2026-12-16):** one record from each of 60 documents
  drawn at random, without replacement, from the 123 ST and 189 TI data files
  in `data/` (a file holds the records from one errata sheet). With no mismatch in 60, the one-sided 95% upper bound
  (Clopper-Pearson, 1 - 0.05^(1/60)) is 4.9% for each manufacturer. It bounds
  the document-weighted error rate for the checked fields: the chance that a
  record picked by first picking a document, then a record in it, is wrong.
  It says less about a document with many records than about the average
  document, and nothing about the fields that are not checked. Drawing
  documents without replacement from a finite set makes the bound slightly
  conservative. ST and TI are not pooled: the two were written by different
  importers.
  The bound covers only the data files that existed when the rounds were
  drawn on 2026-12-16 (123 ST and 189 TI, 162 of them MSP430). It does
  not cover the 270 MSP430 data files, about 9,950 records, added on
  2026-12-17, nor anything added later; for MSP430 see the next point.
- **MSP430 round (2026-12-18):** one record from each of 60 documents drawn
  at random from the 432 MSP430 data files (37 of the 60 added on
  2026-12-17, 23 older). 57 matched and 3 did not, so the one-sided 95% upper
  bound (Clopper-Pearson, 3 in 60) is 12.4%, again document-weighted and for
  the checked fields only. The 2026-12-16 TI bound of 4.9% does not apply to
  MSP430.
  - `ti-msp430f5336-clock-pmm11`: the summary gives DCO thresholds of 4, 7,
    11 and 14 MHz, as in SLAZ654 and SLAZ592; SLAZ446 says 5, 7.5, 10 and
    12.5 MHz.
  - `ti-msp430f6730a-core-cpu22` and `ti-msp430f67771a-core-cpu22`: step 1
    (avoid `@PC` source operands in hand-written assembly) is not in the
    sheets, which give only a compiler table, and the table's MSP430-GCC row
    is left out.
  - **The errors are not independent.** The MSP430 records repeat one text
    per erratum across every sheet that lists it: all 300 CPU22 records share
    the workaround above, and the 175 PMM11 and 175 PMM12 records each share
    one summary and one set of steps. A wrong shared text is wrong on every
    sheet whose wording differs, so two of the three mismatches are one
    error, and the bound says less than its number suggests.
  - **Fixed (#408):** the section of each erratum was read from every sheet
    that carries it (`importers/ti/section_variants.py`, run in CI). All 300
    CPU22 sheets give only the compiler table, so the "avoid @PC" step was
    taken out of every CPU22 record and the MSP430-GCC row added as a step.
    The same 32 sheets (SLAZ274, SLAZ275, SLAZ317 to SLAZ337, SLAZ446,
    SLAZ447, SLAZ490 to SLAZ496) give PMM11 thresholds of 5, 7.5, 10 and
    12.5 MHz and PMM12 waits of 32, 48, 64 or 80 cycles; their 64 records now
    say so, and the other 143 sheets keep 4, 7, 11 and 14 MHz and 32, 48, 80
    or 100 cycles. `tests/query/test_ti_msp430_shared_texts.py` keeps each
    record on its own sheet's values.
  - **Whole check of the shared texts:** every erratum carried by 20 or more
    MSP430 sheets (193 errata, 15,502 records) was then compared with each
    sheet in CI (`importers/ti/shared_text_audit.py`). It groups the sheets
    by wording and lists the numbers, hex values and names with a digit in a
    record that its own sheet does not have. Most of what it lists is
    wording, not error: module names (ADC12_B), low-power modes spelled out
    (LPM2, LPM3, LPM4), page footers and revision tables. Read against the
    sheets, five more errata were wrong on some sheets, 66 records in all,
    now fixed: USB11 cites SLAU319 chapter 1.3.1.3 on 20 sheets, not 1.3.3
    (the 2026-12-16 round marked one of them a match because the chapter is
    not a checked field); SYS14 gives only the 0x0900/0x0908 sequence on 12
    sheets; RTC6 gives larger steps (+12/-4 ppm in BCD, +6 ppm binary up)
    and other scale factors on the four MSP430F5418/19/36/37 sheets, where
    ADC27 also has no REFMSTR/REFCTL0 option; and PMM31 adds ESI on 26
    sheets. The same tests file covers them. The check compares numbers and
    names, so a wording change with no number in it (a "not", a dropped
    sentence) is found only where the sheets fall into different wording
    groups; all 42 errata with more than one group were read.
- **Nordic round (2026-12-18):** Nordic's errata come from only 23 source
  documents (one per SoC revision, each a set of web pages, one per anomaly),
  so 60 documents cannot be drawn. The 60 records were spread as evenly as
  possible over all 23 (`pick --vendor nordic --by-document --total 60`):
  three from most, two or one from the smallest. Each was read against its
  own anomaly page. 58 matched and 2 did not:
  - `nordic-nrf52-811-debug-ctrl-ap-erase-wdt-timeout`: the page's only
    workaround is "Try again."; the record adds a second step drawn from the
    page's Consequences section.
  - `nordic-nrf91-161-usart-tasks-resume-starts-uarte`: clearing ERRORSRC is
    a separate step in the record, but on the page it applies only when
    RXENABLE reads 1.

  Both texts are shared by every SoC that lists the anomaly (seven nRF52
  records for the first, three nRF91 records for the second). All ten pages
  carry the same wording, and the ten records were fixed in #406.

  Records from one document are not independent, so no bound like the
  60-document ones above can be given. Read as if they were independent, 2 in
  60 would give a one-sided 95% upper bound of 10.1%, which understates the
  real uncertainty.

  A page settles the revision it covers and, where it says so, the revision
  the anomaly was inherited from. It never says which revision fixed an
  anomaly. So in 22 of the 58 matches one revision field was not checked: the
  fixed revision (14 records, all `2`) or Revision 1 on a Revision 3 page
  (8 records). Those values rest on the importer's reading of the other
  revisions' documents; each such entry says so in its note.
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
  The MSP430 US15 records ("None (Configure USART for a single stop bit,
  SPB = 0)") keep status `none` with no step, the ST style.
