# Agent behaviour eval

`evals/mcp_eval.py` checks that the server returns the right records. This
eval asks the question behind the project: does a coding agent write firmware
that avoids a known erratum more often when it can query the server?

## Method

- `tasks.yaml` has eight small bare-metal tasks. Each names the chip and its
  silicon revision, as a developer would, and does not mention the erratum.
  Each task also names the record whose workaround it tests.
- `prompt.py` writes the prompt for one task and condition. Every prompt has
  the same rules (one freestanding C file, only `<stdint.h>` and
  `<stdbool.h>`, registers defined by hand, the compile command, no web, no
  files outside the working directory). The "with" prompt adds how to call the
  server's tools through `ask.py` (the same stdio protocol a client uses); the
  "without" prompt says there are no tools.
- Each task went to three fresh coding agents of the same model per condition.
  Answers are in `runs/<date>/with-N/` and `runs/<date>/without-N/`.
- `score.py` compiles each answer freestanding with arm-none-eabi-gcc and
  checks the code, with comments removed, against text patterns for the
  workaround. A check passes when one of its `any` patterns matches and none of
  its `none` patterns does (`none` catches a step the erratum warns against).
  It writes `score.json` with every row and a per-task summary.

    uv run python evals/behaviour/prompt.py stm32h523-lptim-stop with /tmp/out/with-1
    uv run python evals/behaviour/score.py evals/behaviour/runs/2026-12-16

## Result of 2026-12-16

Workaround applied, out of three runs per condition. Every answer compiles.

| Task | Erratum | With the server | Without |
|---|---|---|---|
| mspm0g-flashsec | MSPM0G5187 SYSCTL_ERR_04 | 3/3 | 3/3 |
| stm32wb09-rtc-deepstop | STM32WB09 ES0584 2.5.1 | 3/3 | 0/3 |
| tm4c123-deepsleep-pll | TM4C123 SYSCTL#01 | 3/3 | 3/3 |
| stm32c071-rtc-reinit | STM32C071 ES0618 2.7.1 | 3/3 | 3/3 |
| stm32h523-lptim-stop | STM32H523 LPTIM stuck interrupt on disable | 3/3 | 2/3 |
| nrf54lm20-hfxo-start | nRF54LM20A XOSTART without PLL | 3/3 | 0/3 |
| nrf54l15-radio-tx-sleep | nRF54L15 RADIO payload lost in sleep | 3/3 | 0/3 |
| stm32h543-lse-bypass | STM32H543 LSE analog bypass unreliable | 3/3 | 2/3 |
| **Total** | | **24/24** | **13/24** |

The differences come from three tasks where the agents without the server never
applied the workaround: routing the STM32WB09 RTC alarm to PA8 to wake from
Deepstop, triggering PLLSTART before XOSTART on the nRF54LM20A, and requesting
constant latency while the nRF54L15 RADIO transmits. On the other tasks the
model already knew the fix or the task's wording pointed at it.

The first four tasks ran once per condition before the other four were added;
their second and third runs were made the same day with the same prompts.

## What this does and does not show

- Eight tasks are still few, and they were chosen from errata the project
  holds, so the totals describe these tasks, not errata in general. Three
  runs per condition show the result is stable for these tasks, not a rate.
- Some "without" answers succeed for reasons outside the server. For MSPM0 the
  wording (a boot after a SYSRESET) points at the fix; TM4C123 and STM32C071
  use sequences that are common practice; one STM32H523 run knew the LPTIM
  erratum from training; the STM32H543 task asks for a square-wave clock,
  which points at digital bypass anyway. One STM32H523 run without the server
  cleared ENABLE before resetting LPTIM1, the step the erratum warns against.
- The checks are text patterns. They show that a step is in the code, not that
  it is right: register addresses and bit positions came from the agents'
  memory and were not checked against reference manuals.
- Nothing was run. Simulators such as Renode and QEMU model peripherals as
  documented, not their silicon bugs, so they cannot reproduce an erratum;
  they could only show that the code runs and that the workaround does not
  break the normal behaviour.
- The "without" agents could have read the repository; they were told not to,
  and their answers do not quote it, but that was not enforced.
