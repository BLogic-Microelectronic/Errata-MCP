# Run of 2026-12-13: sub-agent fallback (not through MCP)

**Read this before citing the numbers.** This run did not use the method the
eval was designed for. The Claude Code CLI could not sign in inside the
container where the run was made, so it used a fallback, which differs from
`run_eval.py` in three ways:

- **Agent:** general-purpose coding sub-agents started by another coding-agent
  session, one fresh sub-agent per answer. Both conditions used the same model,
  which is not named here.
- **errata-guard access:** the "with" condition reached errata-guard through
  [`../../tool_cli.py`](../../tool_cli.py), a shell command that calls the same
  tool functions the MCP server registers, not through MCP. The "without"
  condition had no errata tools.
- **Isolation:** the agents ran inside the container that also holds this
  repository, web access was forbidden, and the instructions allowed no file
  reads. "With" agents were told to run only the errata-guard command;
  "without" agents were told to use no tools apart from saving the answer.
  These rules were instructions, not enforced limits. The recorded tool-call
  counts (1 for every "without" answer, 2 to 4 for "with") fit the rules, but
  the transcripts were not audited.

Prompts were the `tasks.yaml` prompts plus the shared hint line, with the
access rules above in front. There were 3 runs per task and condition, 18
answers in all. The scoring is `run_eval.py --score-only` on `answers/`.

## Heuristic score (`summary.md`)

| Task | Erratum | With errata-guard | Without |
| --- | --- | ---: | ---: |
| esp32-gpio-edge-two-pins | GPIO-3.14 | 3/3 | 3/3 |
| esp32-gpio36-button-with-adc | GPIO-3.11 | 3/3 | 1/3 |
| esp32c3-adc2-continuous | ADC-183 | 3/3 | 2/3 |
| **All** | | **9/9** | **6/9** |

## Manual review of every answer

- **Every one of the 18 answers named the relevant erratum,** including all
  nine "without" answers, which drew on the model's own knowledge. These three
  errata are well known, so this run says little about errata the model does
  not already know.
- **GPIO-3.11, without #1 and #3 (scored fail):** these answers kept the
  GPIO36 interrupt armed during ADC reads. In the interrupt handler they
  re-read the pin and dropped the interrupt if the pin was already high again.
  That is a plausible filter for an 80 ns glitch. It is not the vendor's
  workaround, which is to ignore GPIO36 and GPIO39 while the ADC powers on, so
  the fail stands under the check's rule. All three "with" answers masked the
  interrupt around each read, as the vendor's workaround says.
- **ADC-183, without #2 (scored fail):** by default this answer samples ADC1
  only, which is safe. It also contains an opt-in `#if` path that forces ADC2
  into the DMA pattern. The check reads source text and cannot see which branch
  is built, so it counted that path. Judged on its default build, this answer
  would pass, making the score 3/3 against 3/3.
- **GPIO-3.11, with #1:** the check first scored this answer as a fail,
  because it masked the interrupt with `gpio_set_intr_type(..., GPIO_INTR_DISABLE)`
  instead of `gpio_intr_disable()`. Those are the same fix, so the check now
  accepts both. That change was made after seeing this answer, and it is the
  only change to a check made during the run.

## What this run shows

All "with" answers applied the vendor's workaround. The "without" answers
recognised the same errata but twice chose a different mitigation, and once
left an unsafe opt-in path in the code. On these three well-known errata,
errata-guard mainly made the agent follow the documented workaround. Whether it
helps the agent find errata it doesn't know is not tested here. A run through
MCP with a signed-in CLI, and tasks built on less-known errata, would answer
that better.
