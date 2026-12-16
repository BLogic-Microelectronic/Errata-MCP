"""Score the behaviour pilot's answers.

Each answer is a C file at ``<run>/<condition>/<task>.c``. It is compiled
freestanding with arm-none-eabi-gcc for the task's CPU (skipped and marked
``null`` when the compiler is missing), and the workaround checks in
``tasks.yaml`` are matched against the code with comments removed (a check
passes when one of its ``any`` patterns matches and none of its ``none``
patterns does), so a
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
    def hit(patterns: list[str]) -> bool:
        return any(re.search(p, body, re.IGNORECASE) for p in patterns)

    return {
        c["name"]: (hit(c["any"]) if "any" in c else True)
        and not hit(c.get("none", []))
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
    result["summary"] = summarize(result["rows"])
    (run / "score.json").write_text(json.dumps(result, indent=2) + "\n")
    for task, by_cond in result["summary"].items():
        cells = "  ".join(
            f"{c}: {v['workaround']}/{v['runs']} workaround, {v['compiles']} compile"
            for c, v in by_cond.items()
        )
        print(f"{task:26} {cells}")
    return 0


def summarize(rows: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, int]]]:
    """Per task and condition (the directory name before "-<run>"): runs
    answered, how many compiled and how many applied the workaround."""
    out: dict[str, dict[str, dict[str, int]]] = {}
    for r in rows:
        if not r["answered"]:
            continue
        cond = r["condition"].split("-")[0]
        cell = out.setdefault(r["task"], {}).setdefault(
            cond, {"runs": 0, "compiles": 0, "workaround": 0}
        )
        cell["runs"] += 1
        cell["compiles"] += bool(r["compiles"])
        cell["workaround"] += bool(r["workaround"])
    return out


if __name__ == "__main__":
    raise SystemExit(main())
