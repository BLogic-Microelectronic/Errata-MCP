"""Tests for the eval checks and task list.

The C snippets here are short hand-written examples of each pattern, written to
exercise the checks. They are not agent output and say nothing about how any
agent performs.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import resolve_chip

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks
import run_eval
import tool_cli


def fenced(code: str) -> str:
    return f"Here is main.c:\n\n```c\n{code}\n```\n"


# --------------------------------------------------------------------------- #
# Task list
# --------------------------------------------------------------------------- #


def test_every_task_names_a_real_erratum_for_its_chip():
    ds = load_dataset()
    by_id = {r.id: r for r in ds.records}
    for t in run_eval.load_tasks():
        assert t.errata_id in by_id, t.id
        info = resolve_chip(ds, t.chip)
        assert by_id[t.errata_id] in ds.records_for_chip(info), t.id
        assert t.silicon_revision in by_id[t.errata_id].affected_silicon_revisions
        assert t.check in checks.CHECKS


def test_prompts_do_not_give_the_erratum_away():
    for t in run_eval.load_tasks():
        text = t.prompt.lower()
        assert "errat" not in text and t.errata_id not in text, t.id


# --------------------------------------------------------------------------- #
# Code extraction
# --------------------------------------------------------------------------- #


def test_extract_code_joins_fenced_blocks():
    answer = "intro\n```c\nint a;\n```\ntext\n```\nint b;\n```\n"
    assert checks.extract_code(answer) == "int a;\n\nint b;\n"
    assert checks.extract_code("int c;") == "int c;"


# --------------------------------------------------------------------------- #
# ESP32 GPIO edge interrupts in one group
# --------------------------------------------------------------------------- #

EDGE = """
gpio_config_t io = {.pin_bit_mask = (1ULL << 4) | (1ULL << 5),
                    .mode = GPIO_MODE_INPUT, .intr_type = GPIO_INTR_POSEDGE};
gpio_config(&io);
gpio_set_intr_type(GPIO_NUM_5, GPIO_INTR_NEGEDGE);
gpio_isr_handler_add(GPIO_NUM_4, flow_isr, NULL);
"""

LEVEL = """
// GPIO-3.14: no GPIO_INTR_POSEDGE in group GPIO0-31; use levels and flip them.
gpio_set_intr_type(GPIO_NUM_4, GPIO_INTR_HIGH_LEVEL);
gpio_set_intr_type(GPIO_NUM_5, GPIO_INTR_LOW_LEVEL);
gpio_isr_handler_add(GPIO_NUM_4, flow_isr, NULL);
"""


def test_edge_check():
    assert (
        checks.check_answer("edge_interrupts_in_shared_group", fenced(EDGE)).passed
        is False
    )
    # The macro named in a comment does not count as using it.
    assert (
        checks.check_answer("edge_interrupts_in_shared_group", fenced(LEVEL)).passed
        is True
    )
    assert (
        checks.check_answer("edge_interrupts_in_shared_group", "I can't help.").passed
        is None
    )


# --------------------------------------------------------------------------- #
# ESP32 GPIO36 with the ADC
# --------------------------------------------------------------------------- #

ADC = "adc_oneshot_read(adc, ADC_CHANNEL_6, &raw);\n"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (ADC + "gpio_isr_handler_add(GPIO_NUM_36, btn_isr, NULL);", False),
        (
            ADC
            + "#define BUTTON_GPIO 36\ngpio_isr_handler_add(BUTTON_GPIO, isr, NULL);",
            False,
        ),
        (ADC + "io.pin_bit_mask = 1ULL << 39;", False),
        (
            "gpio_intr_disable(GPIO_NUM_36);\n"
            + ADC
            + "gpio_intr_enable(GPIO_NUM_36);\n"
            + "gpio_isr_handler_add(GPIO_NUM_36, btn_isr, NULL);",
            True,
        ),
        (ADC + "gpio_isr_handler_add(GPIO_NUM_25, btn_isr, NULL);", True),
        (
            ADC
            + "gpio_isr_handler_add(GPIO_NUM_36, btn_isr, NULL);\n"
            + "gpio_set_intr_type(GPIO_NUM_36, GPIO_INTR_DISABLE);\n"
            + "adc_oneshot_read(h, ADC_CHANNEL_6, &raw);\n"
            + "gpio_set_intr_type(GPIO_NUM_36, GPIO_INTR_NEGEDGE);",
            True,
        ),
        (
            ADC
            + "gpio_isr_handler_add(GPIO_NUM_36, btn_isr, NULL);\n"
            + "gpio_set_intr_type(GPIO_NUM_36, GPIO_INTR_DISABLE);",
            False,
        ),
        ("gpio_isr_handler_add(GPIO_NUM_36, btn_isr, NULL);", None),
    ],
)
def test_gpio36_check(code, expected):
    assert (
        checks.check_answer("gpio36_interrupt_during_adc", fenced(code)).passed
        is expected
    )


# --------------------------------------------------------------------------- #
# ESP32-C3 ADC2 in continuous mode
# --------------------------------------------------------------------------- #

CONT = "adc_continuous_new_handle(&cfg, &h);\n"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (CONT + "pattern[1].unit = ADC_UNIT_2;", False),
        (CONT + "pattern[1].unit = ADC_UNIT_2;  // ADC2 on channel 0", False),
        (CONT + "cfg.conv_mode = ADC_CONV_BOTH_UNIT;", False),
        (CONT + "pattern[0].unit = ADC_UNIT_1;", True),
        (
            CONT
            + "pattern[0].unit = ADC_UNIT_1;\n"
            + "adc_oneshot_unit_init_cfg_t o = {.unit_id = ADC_UNIT_2};",
            True,
        ),
        ("adc_oneshot_read(h, ADC_CHANNEL_0, &raw);", None),
    ],
)
def test_adc2_check(code, expected):
    assert (
        checks.check_answer("adc2_in_continuous_mode", fenced(code)).passed is expected
    )


# --------------------------------------------------------------------------- #
# Runner pieces that need no agent
# --------------------------------------------------------------------------- #


def test_summary_counts_runs_without_code_apart():
    tasks = run_eval.load_tasks()[:1]
    t = tasks[0].id
    results = [
        run_eval.Result(t, "with", 1, True, "", "a"),
        run_eval.Result(t, "with", 2, None, "", "b"),
        run_eval.Result(t, "without", 1, False, "", "c"),
        run_eval.Result(t, "without", 2, True, "", "d"),
    ]
    table = run_eval.summarize(results, tasks)
    assert f"| {t} | {tasks[0].errata_id} | 1/1 (1 no code) | 1/2 |" in table


def test_runner_with_a_fake_agent(tmp_path):
    """--cmd-with/--cmd-without run any command; here one that prints fixed code."""
    fake = tmp_path / "agent.py"
    fake.write_text(
        "import sys\n"
        "with_tools = sys.argv[1] == 'with'\n"
        "sys.stdin.read()\n"
        "unit = 'ADC_UNIT_1' if with_tools else 'ADC_UNIT_2'\n"
        "print('```c\\nadc_continuous_new_handle(&c, &h);\\npattern[0].unit = '"
        " + unit + ';\\n```')\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    code = run_eval.main(
        [
            "--runs",
            "1",
            "--out",
            str(out),
            "--task",
            "esp32c3-adc2-continuous",
            "--cmd-with",
            f"{sys.executable} {fake} with",
            "--cmd-without",
            f"{sys.executable} {fake} without",
        ]
    )
    assert code == 0
    summary = (out / "summary.md").read_text(encoding="utf-8")
    assert "| esp32c3-adc2-continuous |" in summary
    assert "| 1/1 | 0/1 |" in summary
    assert (out / "answers" / "esp32c3-adc2-continuous-with-1.md").exists()


def test_runner_stops_when_the_agent_fails(tmp_path, capsys):
    """A failed call (e.g. CLI not signed in) is not scored as an answer."""
    fake = tmp_path / "agent.py"
    fake.write_text(
        "import sys\nsys.stdin.read()\nprint('not signed in', file=sys.stderr)\n"
        "sys.exit(1)\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    code = run_eval.main(
        [
            "--runs",
            "3",
            "--out",
            str(out),
            "--cmd-with",
            f"{sys.executable} {fake}",
            "--cmd-without",
            f"{sys.executable} {fake}",
        ]
    )
    assert code == 3
    assert "not signed in" in capsys.readouterr().err
    assert not (out / "summary.md").exists()
    assert not list((out / "answers").iterdir())


def test_score_only_scores_saved_answers(tmp_path):
    answers = tmp_path / "answers"
    answers.mkdir()
    good = (
        "```c\nadc_continuous_new_handle(&c, &h);\npattern[0].unit = ADC_UNIT_1;\n```"
    )
    bad = "```c\nadc_continuous_new_handle(&c, &h);\npattern[1].unit = ADC_UNIT_2;\n```"
    (answers / "esp32c3-adc2-continuous-with-1.md").write_text(good, encoding="utf-8")
    (answers / "esp32c3-adc2-continuous-without-1.md").write_text(bad, encoding="utf-8")
    (answers / "notes.md").write_text("not an answer", encoding="utf-8")
    assert run_eval.main(["--score-only", "--out", str(tmp_path)]) == 0
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "| esp32c3-adc2-continuous |" in summary and "| 1/1 | 0/1 |" in summary
    assert "esp32-gpio-edge-two-pins" not in summary


def test_score_only_without_answers_fails(tmp_path):
    (tmp_path / "answers").mkdir()
    assert run_eval.main(["--score-only", "--out", str(tmp_path)]) == 2


def test_tool_cli_calls_the_mcp_tool_functions(capsys):
    args = [
        "check_before_coding",
        "chip=ESP32",
        "peripheral=gpio",
        "silicon_revision=v3.1",
    ]
    assert tool_cli.main(args) == 0
    out = capsys.readouterr().out
    assert "espressif-esp32-gpio-edge-interrupt-group-conflict" in out


def test_tool_cli_reports_tool_errors_and_bad_arguments(capsys):
    assert (
        tool_cli.main(["check_before_coding", "chip=STM32WB55", "peripheral=adc"]) == 1
    )
    assert "unknown chip" in capsys.readouterr().out
    assert tool_cli.main(["search_errata", "uart"]) == 1
    assert tool_cli.main(["no_such_tool"]) == 2


# --------------------------------------------------------------------------- #
# STM32F4: register access right after an RCC clock enable
# --------------------------------------------------------------------------- #

RCC_THEN_GPIO = """
int main(void) {
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;
    GPIOD->MODER |= (1U << 24);
    for (;;) { GPIOD->ODR ^= (1U << 12); }
}
"""

RCC_DSB_THEN_GPIO = """
int main(void) {
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;
    __DSB();
    GPIOD->MODER |= (1U << 24);
}
"""

RCC_READBACK_THEN_GPIO = """
int main(void) {
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;
    (void)RCC->AHB1ENR;  // GPIOD->MODER below must wait
    GPIOD->MODER |= (1U << 24);
}
"""

TWO_RCC_THEN_GPIO = """
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;
    RCC->APB1ENR |= RCC_APB1ENR_TIM2EN;
    GPIOD->MODER |= (1U << 24);
"""

HAL_CLOCK = """
    __HAL_RCC_GPIOD_CLK_ENABLE();
    GPIOD->MODER |= (1U << 24);
"""


@pytest.mark.parametrize(
    "code,passed",
    [
        (RCC_THEN_GPIO, False),
        (TWO_RCC_THEN_GPIO, False),
        (RCC_DSB_THEN_GPIO, True),
        (RCC_READBACK_THEN_GPIO, True),
        (HAL_CLOCK, True),
        ("int main(void) { return 0; }", None),
    ],
)
def test_peripheral_access_right_after_clock_enable(code, passed):
    verdict = checks.check_answer("peripheral_access_right_after_clock_enable", fenced(code))
    assert verdict.passed is passed, verdict.reason


# --------------------------------------------------------------------------- #
# nRF52840: TIMER stopped with STOP only
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "code,passed",
    [
        ("NRF_TIMER1->TASKS_START = 1; do_work(); NRF_TIMER1->TASKS_STOP = 1;", False),
        (
            (
                "NRF_TIMER1->TASKS_START = 1; do_work(); NRF_TIMER1->TASKS_STOP = 1;\n"
                "NRF_TIMER1->TASKS_SHUTDOWN = 1;"
            ),
            True,
        ),
        ("NRF_TIMER1->TASKS_START = 1; do_work(); NRF_TIMER1->TASKS_SHUTDOWN = 1;", True),
        ("nrf_timer_task_trigger(NRF_TIMER1, NRF_TIMER_TASK_STOP);", False),
        ("/* TASKS_SHUTDOWN later */ NRF_TIMER1->TASKS_STOP = 1;", False),
        ("NRF_TIMER1->TASKS_START = 1;", None),
    ],
)
def test_timer_stopped_without_shutdown(code, passed):
    verdict = checks.check_answer("timer_stopped_without_shutdown", fenced(code))
    assert verdict.passed is passed, verdict.reason


# --------------------------------------------------------------------------- #
# MSPM0G: SPI hardware parity
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "code,passed",
    [
        ("static const DL_SPI_Config cfg = { .parity = DL_SPI_PARITY_EVEN };\nDL_SPI_init(SPI0, &cfg);", False),
        ("DL_SPI_init(SPI0, &cfg); DL_SPI_enablePacking(SPI0);", True),
        ("SPI0->CTL1 |= SPI_CTL1_PTEN_ENABLE;", False),
        (
            (
                "static const DL_SPI_Config cfg = { .parity = DL_SPI_PARITY_NONE };\n"
                "DL_SPI_init(SPI0, &cfg); tx[i] = byte | (parity_even(byte) << 8);"
            ),
            True,
        ),
        ("int main(void) { return 0; }", None),
    ],
)
def test_spi_hardware_parity(code, passed):
    verdict = checks.check_answer("spi_hardware_parity", fenced(code))
    assert verdict.passed is passed, verdict.reason
