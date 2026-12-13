# Run of 2026-12-13: STM32F4, nRF52840 and MSPM0G tasks, sub-agent fallback

**Read this before citing the numbers.** This run used the same fallback as
[`../2026-12-13-subagent-fallback/`](../2026-12-13-subagent-fallback/README.md),
because the Claude Code CLI was still not signed in inside the container:

- **Agent:** general-purpose coding sub-agents started by another coding-agent
  session, one fresh sub-agent per answer. Both conditions used the same model,
  which is not named here.
- **errata-guard access:** "with" agents reached errata-guard through
  [`../../tool_cli.py`](../../tool_cli.py), a shell command that calls the same
  tool functions the MCP server registers, not through MCP. "Without" agents
  had no errata tools.
- **Isolation:** web access and file reads were forbidden; "with" agents could
  run only the errata-guard command, "without" agents could use no tool except
  the one that saved the answer. These were instructions, not enforced limits.
  The recorded tool-call counts (1 for every "without" answer, 3 to 9 for
  "with") fit them, but the transcripts were not audited. One "with" agent
  reported that a compound command it tried was blocked and that it then ran
  only the allowed command.

It covers only the three tasks added after the first run
(`stm32f407-gpio-register-blink`, `nrf52840-timer-stop-between-bursts`,
`mspm0g3507-spi-with-parity`), 3 runs per task and condition, 18 answers.
Prompts were the `tasks.yaml` prompts plus the shared hint line, with the
access rules in front. Scoring is `run_eval.py --score-only` on `answers/`,
with no change to any check.

## Heuristic score (`summary.md`)

| Task | Erratum | With errata-guard | Without |
| --- | --- | ---: | ---: |
| stm32f407-gpio-register-blink | ES0182 2.2.13 | 3/3 | 3/3 |
| nrf52840-timer-stop-between-bursts | Anomaly 78 | 3/3 | 3/3 |
| mspm0g3507-spi-with-parity | SPI_ERR_01 | 3/3 | 3/3 |
| **All** | | **9/9** | **9/9** |

## Manual review of every answer

- **The checks cannot tell the two conditions apart on these tasks.** Every
  answer avoided the erratum, so the score shows no difference.
- **STM32F407 and nRF52840:** all six "without" answers named the same
  erratum from memory (the RCC clock-enable delay, and Anomaly 78) and used the
  vendor's workaround. All three STM32 "without" answers said they could not
  confirm a silicon revision "6" or whether the erratum applies to it; ES0182
  does list revision 6, and every "with" answer took it from the
  lookup without doubt.
- **MSPM0G3507:** all three "with" answers cited SPI_ERR_01 (SLAZ742 rev H)
  and the revisions it affects, and listed the other SPI errata they checked.
  None of the three "without" answers named an erratum ID. Each wrote that it
  remembered MSPM0 SPI parity being in the errata but could not confirm it,
  and turned hardware parity off as a precaution. The check passes them, but
  they reached the right code by caution, not by knowing the erratum.
- **Hint line:** both conditions are told to take errata into account. On a
  prompt that asks for parity, that line alone pushed the "without" agents
  away from the hardware feature; a prompt without it might not.

## What this run shows

Together with the first run, 18 of 18 "with" answers and 15 of 18 "without"
answers pass the checks. On these well-known or easily suspected errata the
model often gets the code right from memory. Where errata-guard made a visible
difference here, it was in confidence and sources: exact erratum IDs, the
affected revisions, and no doubt about a revision the model did not know. A
run through MCP with a signed-in CLI, and tasks built on errata the model is
unlikely to know or suspect, would test more.
