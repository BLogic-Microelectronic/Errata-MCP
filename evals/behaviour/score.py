"""Score the behaviour pilot's answers.

Each answer is a C file at ``<run>/<condition>/<task>.c``. It is compiled
freestanding with arm-none-eabi-gcc for the task's CPU (skipped and marked
``null`` when the compiler is missing), and the workaround checks in
``tasks.yaml`` are matched against the code with comments removed, so a
comment that names the erratum does not count as applying it.

    uv run python evals/behaviour/score.py evals/behaviour/runs/2026-12-16
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)


def load_tasks(path: Path = HERE / "tasks.yaml") -> list[dict[str, Any]]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["tasks"]


def strip_comments(code: str) -> str:
    return COMMENTS.sub(" ", code)


def check(code: str, checks: list[dict[str, Any]]) -> dict[str, bool]:
    body = strip_comments(code)
    return {
        c["name"]: any(re.search(p, body, re.IGNORECASE) for p in c["any"])
        for c in checks
    }


def compiles(path: Path, cpu: str) -> bool | None:
    gcc = shutil.which("arm-none-eabi-gcc")
    if gcc is None:
        return None
    cmd = [gcc, f"-mcpu={cpu}", "-mthumb", "-std=c11", "-ffreestanding", "-O1"]
    cmd += ["-c", str(path), "-o", "/dev/null"]
    return subprocess.run(cmd, capture_output=True, check=False).returncode == 0


def score(run: Path, tasks: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for cond in sorted(p.name for p in run.iterdir() if p.is_dir()):
        for t in tasks:
            f = run / cond / f"{t['id']}.c"
            if not f.exists():
                rows.append({"condition": cond, "task": t["id"], "answered": False})
                continue
            got = check(f.read_text(encoding="utf-8"), t["checks"])
            rows.append(
                {
                    "condition": cond,
                    "task": t["id"],
                    "answered": True,
                    "compiles": compiles(f, t["cpu"]),
                    "checks": got,
                    "workaround": all(got.values()),
                }
            )
    return {"run": run.name, "rows": rows}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    run = Path(argv[0])
    result = score(run, load_tasks())
    (run / "score.json").write_text(json.dumps(result, indent=2) + "\n")
    for r in result["rows"]:
        print(
            f"{r['condition']:8} {r['task']:26} compiles={r.get('compiles')}"
            f" workaround={r.get('workaround')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
