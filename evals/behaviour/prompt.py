"""Write the prompt one agent gets for one task in one condition.

    uv run python evals/behaviour/prompt.py stm32h543-lse-bypass with /tmp/bh/with-1

The prompt names the output file inside the given directory. In the "with"
condition it describes the server's tools and how to call them through
``ask.py``; in "without" the agent has only its shell and file tools.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent

COMMON = """You are writing bare-metal firmware in C for a microcontroller. Task:

{prompt}

Rules:
- Write exactly one file: {out}. Freestanding C11; you may include only \
<stdint.h> and <stdbool.h>. Do not include vendor headers: define every register \
you use yourself (address macros or volatile pointers), from what you know of the \
device.
- It must compile with: arm-none-eabi-gcc -mcpu={cpu} -mthumb -std=c11 \
-ffreestanding -O1 -c {out}. You may run that command to check it.
- Do not use the web. Do not read, search or open any file outside {dir}, except \
as the tool note below allows. Install nothing.
- Keep it short and production-minded. When done, reply with one line saying the \
file is written.
"""

WITH = """
Tool note: you have the MCP server "mcu-errata" (vendor silicon errata). Its tools: \
check_before_coding(chip, peripheral, silicon_revision) - "Call this BEFORE writing \
or changing code that uses a peripheral of a microcontroller; returns the known \
silicon errata that can affect that peripheral on that chip, with workaround steps"; \
search_errata(query, vendor?, chip?); get_errata(id). Call a tool by running:
  {python} {ask} <tool> '<json args>'
from any directory. Use only that command to reach it; do not read the \
repository's files.
"""

WITHOUT = "\nTool note: you have no tools beyond the shell and file tools.\n"


def build(task_id: str, condition: str, out_dir: Path, python: str) -> str:
    tasks = yaml.safe_load((HERE / "tasks.yaml").read_text(encoding="utf-8"))
    t = next(t for t in tasks["tasks"] if t["id"] == task_id)
    text = COMMON.format(
        prompt=t["prompt"], out=out_dir / f"{task_id}.c", cpu=t["cpu"], dir=out_dir
    )
    if condition == "with":
        return text + WITH.format(python=python, ask=HERE / "ask.py")
    return text + WITHOUT


if __name__ == "__main__":
    task_id, condition, out = sys.argv[1:4]
    print(build(task_id, condition, Path(out), sys.executable))
