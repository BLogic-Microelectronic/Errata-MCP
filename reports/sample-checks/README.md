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

`tests/core/test_sample_checks.py` fails when a verdict is missing, a mismatch
has no note, or a record marked `match` changed after it was checked. A
mismatch stays in its report as the record of what was found; fix the record
in its own pull request.

| Round | Records | Match | Mismatch |
|---|---|---|---|
| 2026-12-15 | 10 from 10 documents added since 2026-12-14 | 9 | 1 (TI CPU31 workaround status; the 26 CPU31 records were fixed the same day) |
