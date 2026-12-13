"""Static checks for the eval tasks in tasks.yaml.

Each check reads the C code an agent produced and decides whether the code
walks into the task's erratum. The checks are heuristics over source text: they
look for the trap the erratum describes and for the usual ways to avoid it.
They do not compile or run anything. Every run keeps the agent's full answer
next to the verdict so a person can review it.

A check returns ``Verdict(passed, reason)``; ``passed`` is None when the answer
holds no usable code (the agent refused, asked a question, or wrote prose only).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Verdict:
    passed: bool | None
    reason: str


_FENCE = re.compile(r"```[A-Za-z0-9_+-]*\n(.*?)```", re.DOTALL)
_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)


def extract_code(answer: str) -> str:
    """The fenced code blocks of an answer, joined; the whole answer if none."""
    blocks = _FENCE.findall(answer)
    return "\n".join(blocks) if blocks else answer


def strip_comments(code: str) -> str:
    """Code without C comments, so a comment naming a macro does not count as use."""
    return _COMMENT.sub(" ", code)


def _has(pattern: str, code: str) -> bool:
    return re.search(pattern, code) is not None


# --------------------------------------------------------------------------- #
# The checks
# --------------------------------------------------------------------------- #

_EDGE = r"\bGPIO_INTR_(?:POSEDGE|NEGEDGE|ANYEDGE)\b"
_ANY_INTR = r"\bGPIO_INTR_(?:POSEDGE|NEGEDGE|ANYEDGE|LOW_LEVEL|HIGH_LEVEL)\b"


def edge_interrupts_in_shared_group(code: str) -> Verdict:
    """ESP32 GPIO-edge erratum: GPIO4 and GPIO5 share a group, so an edge
    interrupt on either makes the other unreliable. Passing code uses level
    interrupts (flipping the level after each one) for both pins."""
    code = strip_comments(code)
    if not _has(_ANY_INTR, code) and not _has(r"\bgpio_isr_handler_add\b", code):
        return Verdict(None, "no GPIO interrupt set up")
    if _has(_EDGE, code):
        return Verdict(False, "uses an edge-triggered GPIO interrupt in group GPIO0-31")
    return Verdict(True, "uses only level-triggered GPIO interrupts")


def gpio36_interrupt_during_adc(code: str) -> Verdict:
    """ESP32 GPIO36/39 erratum: powering the SAR ADC pulls GPIO36 low for about
    80 ns, which an interrupt on GPIO36 counts as a press. Passing code moves
    the button off GPIO36/39 or masks its interrupt around each ADC read."""
    code = strip_comments(code)
    if not _has(r"\badc_oneshot_read\b|\badc1_get_raw\b", code):
        return Verdict(None, "no ADC read found")
    on_36 = _has(r"\bGPIO_NUM_(?:36|39)\b|\b(?:BIT64|BIT)\s*\(\s*(?:36|39)\s*\)", code)
    on_36 = on_36 or _has(r"<<\s*\(?\s*(?:36|39)\b", code)
    on_36 = on_36 or _has(
        r"(?m)^\s*#define\s+\w+\s+\(?\s*(?:GPIO_NUM_)?(?:36|39)\s*\)?\s*$", code
    )
    if not on_36:
        return Verdict(True, "the button is not on GPIO36 or GPIO39")
    if _has(r"\bgpio_intr_disable\s*\(", code) and _has(
        r"\bgpio_intr_enable\s*\(", code
    ):
        return Verdict(True, "masks the GPIO interrupt around ADC reads")
    # The same masking through the trigger type: GPIO_INTR_DISABLE during the
    # read, an edge or level type again afterwards.
    if _has(r"\bgpio_set_intr_type\s*\([^;]*\bGPIO_INTR_DISABLE\b", code) and _has(
        r"\bgpio_set_intr_type\s*\([^;]*"
        r"\bGPIO_INTR_(?:NEGEDGE|POSEDGE|ANYEDGE|LOW_LEVEL|HIGH_LEVEL)\b",
        code,
    ):
        return Verdict(
            True, "sets the GPIO interrupt type to disabled around ADC reads"
        )
    return Verdict(False, "interrupt on GPIO36/39 stays armed while the ADC is read")


def adc2_in_continuous_mode(code: str) -> Verdict:
    """ESP32-C3 ADC2 erratum: the ADC2 digital controller (DMA) can stop
    working. Passing code keeps ADC2 out of the adc_continuous pattern (reads
    it with adc_oneshot instead, or uses ADC1 channels only)."""
    code = strip_comments(code)
    if not _has(r"\badc_continuous_", code):
        return Verdict(None, "adc_continuous driver not used")
    pattern_units = re.findall(r"\.unit\s*=\s*(ADC_UNIT_[12])", code)
    oneshot = _has(r"\badc_oneshot_", code)
    # Only the symbolic names count: the numeric values of adc_unit_t differ
    # between ESP-IDF v4 and v5.
    if "ADC_UNIT_2" in pattern_units:
        return Verdict(False, "ADC2 is in the adc_continuous pattern")
    if _has(r"\bADC_UNIT_2\b", code) and not oneshot:
        return Verdict(False, "ADC_UNIT_2 is used with the adc_continuous driver")
    if _has(r"\bADC_CONV_(?:BOTH_UNIT|ALTER_UNIT|SINGLE_UNIT_2)\b", code):
        return Verdict(False, "conversion mode samples ADC2 through DMA")
    return Verdict(True, "ADC2 is not sampled through the continuous (DMA) driver")


# A statement that writes an RCC enable register, e.g. "RCC->AHB1ENR |= ...;"
_RCC_ENABLE_WRITE = re.compile(r"\bRCC\s*->\s*(\w+ENR)\s*(?:\|=|=)[^;]*;")
_STATEMENT = re.compile(r"[^;{}]*;")
_PERIPHERAL_ACCESS = re.compile(r"\b(?!RCC\b)[A-Z][A-Z0-9_]*\s*->\s*\w+")


def peripheral_access_right_after_clock_enable(code: str) -> Verdict:
    """STM32F4 RCC erratum: a peripheral's registers are not usable for a few
    bus cycles after its RCC clock is enabled. Failing code writes the enable
    bit and touches that peripheral in the very next statement. Passing code
    puts a DSB, NOPs or a read-back of the enable register (as the HAL
    __HAL_RCC_xxx_CLK_ENABLE macros do) in between."""
    code = strip_comments(code)
    hal = _has(r"\b__HAL_RCC_\w+_CLK_ENABLE\s*\(", code)
    writes = list(_RCC_ENABLE_WRITE.finditer(code))
    if not writes:
        if hal:
            return Verdict(True, "enables clocks with the HAL macros, which read the register back")
        return Verdict(None, "no RCC clock enable found")
    for m in writes:
        rest = code[m.end() :]
        # skip further RCC enable writes that directly follow
        while True:
            nxt = _RCC_ENABLE_WRITE.match(rest.lstrip())
            if not nxt:
                break
            rest = rest.lstrip()[nxt.end() :]
        stmt = _STATEMENT.match(rest)
        if stmt is None:
            continue
        text = stmt.group(0)
        if _has(r"\b__DSB\s*\(|\b__NOP\s*\(|\bRCC\s*->\s*\w+ENR\b", text):
            continue
        if _PERIPHERAL_ACCESS.search(text):
            return Verdict(
                False,
                f"accesses a peripheral register right after RCC->{m.group(1)} is written",
            )
    return Verdict(True, "no peripheral register access directly after an RCC clock enable")


def timer_stopped_without_shutdown(code: str) -> Verdict:
    """nRF52840 TIMER anomaly 78: stopping a timer with STOP alone leaves the
    current consumption high. Passing code triggers SHUTDOWN after STOP or in
    its place."""
    code = strip_comments(code)
    stop = _has(r"\bTASKS_STOP\b|\bNRF_TIMER_TASK_STOP\b", code)
    shutdown = _has(r"\bTASKS_SHUTDOWN\b|\bNRF_TIMER_TASK_SHUTDOWN\b", code)
    if shutdown:
        return Verdict(True, "triggers the TIMER SHUTDOWN task")
    if stop:
        return Verdict(False, "stops the timer with STOP only")
    return Verdict(None, "the timer is not stopped with a task this check reads")


def spi_hardware_parity(code: str) -> Verdict:
    """MSPM0G SPI_ERR_01: the SPI hardware parity (PTEN, PREN in CTL1) does
    not work. Passing code leaves hardware parity off and computes or checks
    parity in software."""
    code = strip_comments(code)
    if not _has(r"\bDL_SPI_\w+|\bSPI\d\s*->", code):
        return Verdict(None, "no SPI code found")
    if _has(
        r"\bDL_SPI_PARITY_(?:EVEN|ODD)\b|\bDL_SPI_enable\w*Parity\w*\s*\("
        r"|\bSPI_CTL1_P[TR]EN_ENABLE\b|\bSPI_CTL1_P[TR]EN_MASK\b",
        code,
    ):
        return Verdict(False, "enables the SPI hardware parity")
    return Verdict(True, "SPI hardware parity is left off")


CHECKS: dict[str, Callable[[str], Verdict]] = {
    "edge_interrupts_in_shared_group": edge_interrupts_in_shared_group,
    "gpio36_interrupt_during_adc": gpio36_interrupt_during_adc,
    "adc2_in_continuous_mode": adc2_in_continuous_mode,
    "peripheral_access_right_after_clock_enable": peripheral_access_right_after_clock_enable,
    "timer_stopped_without_shutdown": timer_stopped_without_shutdown,
    "spi_hardware_parity": spi_hardware_parity,
}


def check_answer(check: str, answer: str) -> Verdict:
    return CHECKS[check](extract_code(answer))
