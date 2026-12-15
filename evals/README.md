# MCP eval

`questions.yaml` is a fixed set of questions an agent would put to the server,
each with the tool, its arguments and the errata ids the answer must (or must
not) contain. `mcp_eval.py` starts the server over stdio on the bundled data,
asks them all and scores the answers; `results/` keeps the saved runs.

    uv run python evals/mcp_eval.py run                    # print a summary
    uv run python evals/mcp_eval.py run --save 2026-12-15  # keep the result

`tests/query/test_mcp_eval.py` runs the set in CI and fails when a question
that passed in the latest saved result, or a question added since, fails now.
A question that fails in a saved result is a known gap, listed there with its
problems.

| Run | Questions | Passed | Server start |
|---|---|---|---|
| 2026-12-15 | 71 (16 hand-written, 55 generated: 4 records per vendor) | 71 | 4.1 s |
