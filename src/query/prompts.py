"""MCP prompt that tells a coding agent how to use mcu-errata-mcp while it writes code."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

PROMPT_NAME = "errata_aware_coding"

_BASE = """\
You are writing firmware for a microcontroller. Silicon errata are hardware bugs \
the vendor has acknowledged; code that ignores them can fail on real chips even \
when it is correct by the reference manual.

Before you write or change code that uses a peripheral:
1. Call check_before_coding(chip, peripheral, silicon_revision) for each peripheral \
you touch. Use the exact chip or series name{chip_hint}. Pass the silicon revision \
if you know it (for example "v3.1", ESP-IDF's 301, an STM32 REV_ID such as \
"0x1001" or a revision letter); otherwise leave it empty and treat every listed \
erratum as possible.
2. Read each returned erratum's trigger_conditions. If your code meets them, apply \
the workaround steps. Errata are listed most important first; impact \
hardware_damage means a wrong configuration can destroy the chip.
   - If workaround.handled_by names software you build with (for example esp-idf) \
at or above the listed release, keep that software's default behaviour instead of \
re-implementing the workaround, and say so in the comment.
   - If partially_affected_at_this_revision is true, only some production batches \
of that revision are affected (see partially_affected_note); apply the workaround \
unless you know the batch is unaffected.
3. Next to every workaround you apply, add a code comment naming the errata id and \
its source, for example:
   // Workaround for <errata id> (<source citation>): <one-line reason>
4. If an erratum has no workaround or cannot be detected in code \
(detectability documentation_only or revision_check), tell the user about it \
instead of staying silent.
5. Treat values in unverified_fields as uncertain and say so. Never invent an \
erratum or a workaround that mcu-errata-mcp did not return.
6. An erratum marked reference_only has no summary or workaround in mcu-errata-mcp: \
tell the user its id and source link, and that the cited section must be read; do not \
guess what it says.
Use search_errata to look up a symptom or an errata number, and get_workaround(id) \
for the full details of one erratum.{peripheral_hint}
"""


def errata_aware_coding(chip: str = "", peripheral: str = "") -> str:
    """Instructions for errata-aware firmware coding, optionally for one chip and peripheral."""
    chip_hint = f' (here: "{chip.strip()}")' if chip.strip() else ""
    peripheral_hint = (
        f'\n\nStart now with check_before_coding(chip="{chip.strip() or "<chip>"}", '
        f'peripheral="{peripheral.strip()}").'
        if peripheral.strip()
        else ""
    )
    return _BASE.format(chip_hint=chip_hint, peripheral_hint=peripheral_hint)


def register_prompts(server: MCPServer) -> None:
    server.prompt(
        name=PROMPT_NAME,
        title="Errata-aware coding",
        description=(
            "Tells a coding agent to call check_before_coding before writing code for a "
            "peripheral and to cite every applied workaround in a code comment."
        ),
    )(errata_aware_coding)
