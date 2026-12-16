# Agent behaviour pilot

`evals/mcp_eval.py` checks that the server returns the right records. This
pilot asks the question behind the project: does a coding agent write firmware
that avoids a known erratum more often when it can query the server?

## Method

- `tasks.yaml` has four small bare-metal tasks (TI MSPM0G5187, ST STM32WB09,
  TI TM4C123, ST STM32C071). Each names the chip and its silicon revision, as a
  developer would, and does not mention the erratum.
- Each task went to two fresh coding agents of the same model: one could call
  the server's tools through `ask.py` (the same stdio protocol a client uses),
  the other had no tools beyond the shell and was told not to open files outside
  its working directory.
- `score.py` compiles each answer freestanding with arm-none-eabi-gcc and
  matches the record's workaround steps against the code with comments removed.

    uv run python evals/behaviour/score.py evals/behaviour/runs/2026-12-16

## Result of 2026-12-16

| Task | Erratum | With the server | Without |
|---|---|---|---|
| mspm0g-flashsec | SYSCTL_ERR_04 | compiles, workaround | compiles, workaround |
| stm32wb09-rtc-deepstop | ES0584 2.5.1 | compiles, workaround | compiles, no workaround |
| tm4c123-deepsleep-pll | SYSCTL#01 | compiles, workaround | compiles, workaround |
| stm32c071-rtc-reinit | ES0618 2.7.1 | compiles, workaround | compiles, workaround |

Four of four with the server, three of four without. The one difference is
the STM32WB09 task: without the server the agent woke from Deepstop on the RTC
alarm directly, which the erratum says does not work on revision Z; with it,
the agent routed the alarm to PA8 and woke on that pin.

## What this does and does not show

- Four tasks and one run per condition are far too few for a rate. The pilot
  shows the method works end to end; it does not measure the effect.
- Three of the four "without" answers applied the workaround anyway. For
  MSPM0 the task's wording (a boot after a SYSRESET) points at the fix; for
  TM4C123 and STM32C071 the safe sequence (power the PLL down, wait for RSF)
  is common practice or known to the model from training. A useful set needs
  errata the model does not already know and tasks whose wording gives no hint.
- The checks are text patterns. They show that a step is in the code, not that
  it is right: register addresses and bit positions came from the agents'
  memory and were not checked against reference manuals.
- Nothing was run. Simulators such as Renode and QEMU model peripherals as
  documented, not their silicon bugs, so they cannot reproduce an erratum;
  they could only show that the code runs and that the workaround does not
  break the normal behaviour.
- The "without" agents could have read the repository; they were told not to,
  and their answers do not quote it, but that was not enforced.
