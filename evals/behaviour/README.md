# Agent behaviour eval

`evals/mcp_eval.py` checks that the server returns the right records. This
eval asks the question behind the project: does a coding agent write firmware
that avoids a known erratum more often when it can query the server?

## Method

- `tasks.yaml` has fourteen small bare-metal tasks. Each names the chip and its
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
| nrf54l15-system-off | nRF54L15 System OFF current after reset | 3/3 | 0/3 |
| nrf54l15-spim-mode0 | nRF54L15 SPIM wrong MOSI data with CPHA 0 | 3/3 | 0/3 |
| stm32u073-dac-init | STM32U073 DAC MODE set before data write | 3/3 | 1/3 |
| stm32u073-usb-suspend | STM32U073 USB false wakeup on suspend | 3/3 | 0/3 |
| nrf54l15-radio-802154 | nRF54L15 802.15.4 band edge emissions | 3/3 | 0/3 |
| nrf54l15-reset-reason | nRF54L15 RESETREAS extra wake-up source | 3/3 | 0/3 |
| **Total** | | **42/42** | **14/42** |

The differences come from tasks where the workaround is not in the model's
training: in seven of them the agents without the server never applied it
(STM32WB09 Deepstop wakeup through PA8, nRF54LM20A PLLSTART, nRF54L15 constant
latency during TX, the nRF54L15 System OFF, SPIM and 802.15.4 register writes,
the STM32U073 USB reset before suspend). On the first four tasks the model
already knew the fix or the task's wording pointed at it. The last five tasks
and the RESETREAS task were picked after the first eight showed that pattern,
from errata whose workaround is an undocumented register write or an unusual
ordering: 18 of 18 with the server, 1 of 18 without.

A fifteenth task (STM32U073 DMA: never clear GIF while a channel is active) was
run and dropped: no answer named CGIF, but several wrote the ISR value back to
IFCR, which may include GIF, and the text check could not tell them apart.

The tasks were added in four rounds on the same day (four, four, five, one); the
first four ran once per condition before their second and third runs were made
with the same prompts. The STM32U073 DAC run without the server that passed
knew the erratum: its comment names the workaround.

## What this does and does not show

- Fourteen tasks are still few, and they were chosen from errata the project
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
