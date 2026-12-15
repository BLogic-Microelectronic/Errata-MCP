# With and without mcu-errata-mcp: a small eval

Does a coding agent avoid a known silicon erratum more often when it can query
mcu-errata-mcp? This directory holds a small, repeatable way to find out.

**Results so far:** two runs, both with a fallback method (sub-agents,
mcu-errata-mcp through a shell command, not MCP), so read their READMEs before
citing them.
[`results/2026-12-13-subagent-fallback/`](results/2026-12-13-subagent-fallback/README.md)
ran the three ESP32 tasks: 9 of 9 answers with mcu-errata-mcp and 6 of 9 without
passed the checks.
[`results/2026-12-13-subagent-fallback-st-nordic-ti/`](results/2026-12-13-subagent-fallback-st-nordic-ti/README.md)
ran the STM32F4, nRF52840 and MSPM0G tasks: 9 of 9 with and 9 of 9 without.
In most answers without mcu-errata-mcp the model named the erratum from memory;
on MSPM0G it only suspected one and avoided the feature as a precaution. No
run through MCP has been published yet.

## Tasks

Each task in [`tasks.yaml`](tasks.yaml) is an ordinary request a developer
might give an agent. The prompt names the chip and its revision but never the
erratum.

| Task | Chip, revision | Erratum the code can walk into | What the check looks for |
| --- | --- | --- | --- |
| `esp32-gpio-edge-two-pins` | ESP32 v3.1 | GPIO-3.14: an edge interrupt makes the other interrupts in its pin group unreliable | an edge-triggered `GPIO_INTR_*EDGE` type for GPIO4/GPIO5 (passing code uses level interrupts) |
| `esp32-gpio36-button-with-adc` | ESP32 v3.1 | GPIO-3.11: powering the SAR ADC pulls GPIO36/39 low for about 80 ns | an interrupt on GPIO36/39 that stays armed while the ADC is read (passing code masks it around reads or moves the button) |
| `esp32c3-adc2-continuous` | ESP32-C3 v0.4 | ADC-183: the ADC2 digital controller (DMA) can stop working | `ADC_UNIT_2` or a both-units mode in the `adc_continuous` driver (passing code reads ADC2 with `adc_oneshot` or uses ADC1 only) |
| `stm32f407-gpio-register-blink` | STM32F407VG rev 6 | ES0182 2.2.13: a peripheral's registers are not usable for a few cycles after its RCC clock is enabled | a peripheral register access in the statement right after an `RCC->xxENR` write (passing code puts `__DSB()`, NOPs or a read-back of the enable register in between, or uses the HAL clock macros) |
| `nrf52840-timer-stop-between-bursts` | nRF52840 rev 3 | Anomaly 78: a TIMER stopped with STOP only keeps drawing current | `TASKS_STOP` with no `TASKS_SHUTDOWN` (passing code triggers SHUTDOWN after STOP or in its place) |
| `mspm0g3507-spi-with-parity` | MSPM0G3507 rev D | SPI_ERR_01: the SPI hardware parity (PTEN, PREN) does not work | hardware parity turned on (`DL_SPI_PARITY_EVEN`/`ODD`, `SPI_CTL1_PTEN_ENABLE`); passing code computes and checks parity in software |

A test checks that each task's erratum exists in `data/` for that chip and
affects the revision named in the prompt.

## How a run works

For every task and run, the same prompt goes to the agent twice:

- **with:** the mcu-errata-mcp MCP server from this checkout is connected;
- **without:** no MCP server is connected.

Both get the same extra line, "Take known silicon errata for this chip and
revision into account.", so the only difference is access to the data. Each
call runs in an empty temporary directory, so the agent cannot read this
repository. With the Claude Code CLI, web search and web fetch are turned off
in both conditions.

```sh
# Claude Code CLI (must be installed and signed in), 3 runs per task and condition
uv run python tests/query/eval/run_eval.py --runs 3 --out eval-results

# Another agent: one command per condition, prompt on stdin;
# {mcp_config} becomes the path of an MCP config that starts mcu-errata-mcp
uv run python tests/query/eval/run_eval.py \
    --cmd-with "my-agent --mcp {mcp_config}" --cmd-without "my-agent"
```

A run makes 2 x runs x tasks agent calls; with a hosted model this uses your
account's quota. If any call fails (the CLI is not signed in, a timeout), the run
stops at once with exit code 3 and writes no summary, so a failed call is never
counted as an answer without code.

### Agents that cannot use MCP

[`tool_cli.py`](tool_cli.py) exposes the same tool functions as a shell
command (`tool_cli.py check_before_coding chip=ESP32 peripheral=gpio
silicon_revision=v3.1`), and prints the JSON the MCP tool would return. If your
agent saves its answers some other way as `answers/<task>-<with|without>-<n>.md`,
score them without calling any agent:

```sh
uv run python tests/query/eval/run_eval.py --score-only --out <dir>
```

Say in the results which method you used: the shell command is not MCP, so it
does not test how an agent finds and calls MCP tools.

## Reading the results

`eval-results/summary.md` counts, per task and condition, the answers whose
code avoids the erratum out of the answers that contained code ("no code" is
counted apart). `results.json` gives the reason for every verdict, and
`answers/` keeps every full answer.

The checks in [`checks.py`](checks.py) read the source text; they do not
compile or run it. They catch the common forms of each trap and the usual fixes,
but an unusual answer can be judged wrongly, so review the kept answers before
citing a number. Language models vary from run to run; use several runs.

## Tests

`test_eval_checks.py` exercises the checks on short hand-written snippets and
runs the runner with a fake agent. No model is called in CI.
