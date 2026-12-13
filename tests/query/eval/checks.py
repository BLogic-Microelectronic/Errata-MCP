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


CHECKS: dict[str, Callable[[str], Verdict]] = {
    "edge_interrupts_in_shared_group": edge_interrupts_in_shared_group,
    "gpio36_interrupt_during_adc": gpio36_interrupt_during_adc,
    "adc2_in_continuous_mode": adc2_in_continuous_mode,
}


def check_answer(check: str, answer: str) -> Verdict:
    return CHECKS[check](extract_code(answer))
