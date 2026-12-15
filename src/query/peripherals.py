"""Peripheral names and their synonyms across vendors.

Records store a canonical peripheral name from the shared vocabulary
(schema/peripherals.yaml, read through ``mcu_errata_mcp.core.peripheral_vocabulary``):
"can" for Espressif TWAI and STM32 bxCAN alike. Agents use whatever word they
think of. A query word is expanded to its whole synonym group, then matched
against a record's ``peripheral`` (direct match) and its ``tags`` (related
match: e.g. a CPU erratum about UART FIFO reads is tagged "uart").

The core vocabulary decides which names are the same block. ``SEARCH_EXTRAS``
below only adds everyday words an agent may type ("serial", "usb", "pll") to
those groups; it never splits or renames a core group.
"""

from __future__ import annotations

import re
from itertools import pairwise

from mcu_errata_mcp.core import ErrataRecord, peripheral_vocabulary

# Extra query words, grouped with the core name(s) they mean. A group that
# shares a word with a core group is merged into it. Compare compacted (lower
# case, no separators): "usb-otg", "usb_otg" and "USB OTG" are equal.
SEARCH_EXTRAS: tuple[frozenset[str], ...] = tuple(
    frozenset(g)
    for g in (
        {"adc", "saradc", "sar_adc", "analog_to_digital"},
        {"dac"},
        {"dma", "gdma"},
        {"gpio", "io", "pin", "pins"},
        {"i2c", "iic", "twi"},
        {"i2s", "audio_interface"},
        {"spi"},
        # QSPI is its own block on Nordic chips (core name "qspi").
        {"qspi", "quad_spi"},
        {"uart", "usart", "serial"},
        {"can", "twai", "bxcan", "fdcan"},
        # Nordic's USB device block (USBD) answers "usb" too.
        {"usb_otg", "usb", "otg", "usb_otg_fs", "usb_otg_hs", "usbd"},
        {"ethernet", "eth", "emac", "rmii", "mii"},
        {"sdio", "sdmmc"},
        {"fsmc", "fmc"},
        {"timer", "tim", "timers", "gptimer"},
        {"rtc"},
        {
            "power",
            "pwr",
            "pmu",
            "sleep",
            "low_power",
            "deep_sleep",
            "light_sleep",
            "sleep_mode",
            "stop_mode",
            "standby",
            "pm",
            "power_management",
        },
        # Interrupt handling: Espressif records tag "interrupts", ST records
        # "interrupt" and "nvic"; EXTI is ST's external interrupt controller.
        {"exti", "interrupt", "interrupts", "irq", "isr", "intr", "nvic"},
        {"clock", "rcc", "clk", "pll", "apll", "dfs"},
        # BOD (brownout detector) is the name ESP-IDF and most datasheets use.
        {"reset", "bor", "bod", "brownout", "brownout_detector"},
        {"watchdog", "wdt", "iwdg", "wwdg"},
        {"flash", "spi_flash"},
        {"core", "cpu"},
        {"cache"},
        {"debug", "jtag", "swd"},
        {"system"},
        {"ledc", "pwm", "led_pwm"},
        {"rmt", "remote_control"},
        {"touch", "touch_sensor", "touchpad"},
        {"ulp", "ulp_coprocessor"},
        {"lcd", "lcd_cam", "display", "rgb_lcd"},
        {"psram", "spiram", "external_ram"},
    )
)


def compact(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def _build_groups() -> tuple[frozenset[str], ...]:
    """Core vocabulary groups, each widened with the extra words that touch it."""
    vocab = peripheral_vocabulary()
    groups = [
        {compact(c), *(compact(s) for s in syns)} for c, syns in vocab.synonyms.items()
    ]
    for extra in SEARCH_EXTRAS:
        words = {compact(w) for w in extra}
        touching = [g for g in groups if g & words]
        merged = words.union(*touching)
        groups = [g for g in groups if not g & words] + [merged]
    return tuple(frozenset(g) for g in groups)


SYNONYM_GROUPS: tuple[frozenset[str], ...] = _build_groups()

_BY_WORD: dict[str, frozenset[str]] = {}
for _group in SYNONYM_GROUPS:
    for _w in _group:
        _BY_WORD[_w] = _group


def is_peripheral_word(word: str) -> bool:
    """True if ``word`` names a peripheral (core vocabulary or a search extra)."""
    return compact(word) in _BY_WORD


def expand(peripheral: str) -> frozenset[str]:
    """The compacted synonym group of ``peripheral`` (just itself if unknown)."""
    c = compact(peripheral)
    return _BY_WORD.get(c, frozenset({c}))


# Leading words of ESP-IDF component and STM32 HAL names that do not name a
# block: "esp_sleep", "driver/i2c", "hal_uart", "ll_adc".
_NAME_PREFIXES = frozenset({"esp", "driver", "hal", "ll", "soc"})


def _canonical(group: frozenset[str]) -> str:
    """The core vocabulary name of a synonym group (its first word if none)."""
    keys = {compact(k): k for k in peripheral_vocabulary().synonyms}
    return min((keys[w] for w in group if w in keys), default=min(group))


def expand_name(peripheral: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """Synonym words for ``peripheral``, read part by part when it is a compound name.

    A known word ("twai", "usb-otg", "deep sleep") expands to its group, and the
    second value is empty. An unknown compound name such as ESP-IDF's
    "adc_continuous", "esp_sleep" or "spi_master" is split at its separators;
    every part (or pair of adjacent parts) that names a peripheral adds its group,
    and the second value lists those peripherals so the answer can say how the
    name was read. A name with no known part expands to itself.
    """
    c = compact(peripheral)
    if c in _BY_WORD:
        return _BY_WORD[c], ()
    parts = [p for p in re.split(r"[^a-z0-9]+", peripheral.lower()) if p]
    while parts and parts[0] in _NAME_PREFIXES:
        parts = parts[1:]
    candidates = parts + [a + b for a, b in pairwise(parts)]
    groups = list(dict.fromkeys(_BY_WORD[w] for w in candidates if w in _BY_WORD))
    if not groups:
        return frozenset({c}), ()
    return frozenset().union(*groups), tuple(_canonical(g) for g in groups)


def match_kind(record: ErrataRecord, words: frozenset[str]) -> str | None:
    """'peripheral' if the record's peripheral is in ``words``, 'related' if a tag is, else None."""
    if compact(record.peripheral) in words:
        return "peripheral"
    if any(compact(t) in words for t in record.tags):
        return "related"
    return None
