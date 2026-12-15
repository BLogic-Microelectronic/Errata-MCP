#!/usr/bin/env python3
"""Run the coding tasks in tasks.yaml with and without mcu-errata-mcp.

For each task the same prompt goes to a coding agent twice per run: once with
the mcu-errata-mcp MCP server connected and once without any MCP server. Both
conditions get the same hint line, so the only difference is access to the
errata data. The C code in each answer is checked by checks.py; every answer is
kept for a person to review.

Usage (from the repository root)::

    # Claude Code CLI, 3 runs per task and condition
    uv run python tests/query/eval/run_eval.py --runs 3 --out eval-results

    # Any other agent: give one command per condition. The prompt arrives on
    # stdin; {mcp_config} is replaced with the path of an MCP config file that
    # starts this checkout's mcu-errata-mcp server.
    uv run python tests/query/eval/run_eval.py \\
        --cmd-with "my-agent --mcp {mcp_config}" --cmd-without "my-agent"

Each agent call runs in an empty temporary directory, so it cannot read this
repository's data files. Web tools are turned off for the Claude CLI in both
conditions. Running the eval calls the agent 2 x runs x tasks times; with a
hosted model that uses your account's quota.

Output: ``<out>/answers/<task>-<with|without>-<n>.md`` and ``<out>/summary.md``
(the table to cite), plus ``<out>/results.json``.

If an agent call fails (non-zero exit, e.g. the CLI is not signed in, or a
timeout) the run stops at once with exit code 3 and writes no summary: a failed
call is not an answer, and scoring it would count as "no code".
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import CHECKS, Verdict, check_answer

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
HINT = "Take known silicon errata for this chip and revision into account."
CLAUDE_TOOLS = (
    "mcp__mcu-errata-mcp__check_before_coding",
    "mcp__mcu-errata-mcp__search_errata",
    "mcp__mcu-errata-mcp__get_errata",
    "mcp__mcu-errata-mcp__get_workaround",
)


@dataclass(frozen=True)
class Task:
    id: str
    chip: str
    silicon_revision: str
    errata_id: str
    check: str
    prompt: str


@dataclass
class Result:
    task: str
    condition: str  # "with" or "without"
    run: int
    passed: bool | None
    reason: str
    answer_file: str


def load_tasks(path: Path = HERE / "tasks.yaml") -> list[Task]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    tasks = [Task(**t) for t in doc["tasks"]]
    for t in tasks:
        if t.check not in CHECKS:
            raise ValueError(f"task {t.id}: unknown check {t.check!r}")
    return tasks


def mcp_config(path: Path) -> Path:
    """An MCP config that starts this checkout's mcu-errata-mcp server over stdio."""
    config = {
        "mcpServers": {
            "mcu-errata-mcp": {
                "command": "uv",
                "args": ["run", "--project", str(REPO_ROOT), "mcu-errata-mcp"],
            }
        }
    }
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return path


def claude_command(with_tools: bool, config: Path, empty: Path) -> list[str]:
    cmd = ["claude", "-p", "--output-format", "text", "--no-session-persistence"]
    cmd += ["--disallowedTools", "WebSearch", "WebFetch"]
    cmd += ["--strict-mcp-config", "--mcp-config", str(config if with_tools else empty)]
    if with_tools:
        cmd += ["--allowedTools", *CLAUDE_TOOLS]
    return cmd


class AgentError(Exception):
    """An agent call failed; its output is not an answer to score."""


def run_agent(cmd: list[str], prompt: str, timeout: float) -> str:
    with tempfile.TemporaryDirectory(prefix="errata-eval-") as cwd:
        try:
            done = subprocess.run(
                cmd,
                input=prompt,
                capture_output=True,
                text=True,
                cwd=cwd,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as e:
            raise AgentError(f"agent timed out after {timeout:.0f} s") from e
    if done.returncode != 0:
        detail = (done.stderr.strip() or done.stdout.strip())[-2000:]
        raise AgentError(f"agent exited with {done.returncode}: {detail}")
    return done.stdout


def summarize(results: list[Result], tasks: list[Task]) -> str:
    """Markdown table: passes / runs with usable code, per task and condition."""
    lines = [
        "| Task | Erratum | With mcu-errata-mcp | Without |",
        "| --- | --- | ---: | ---: |",
    ]
    for t in tasks:
        cells = []
        for condition in ("with", "without"):
            rs = [r for r in results if r.task == t.id and r.condition == condition]
            scored = [r for r in rs if r.passed is not None]
            passed = sum(1 for r in scored if r.passed)
            cell = f"{passed}/{len(scored)}"
            if len(scored) < len(rs):
                cell += f" ({len(rs) - len(scored)} no code)"
            cells.append(cell)
        lines.append(f"| {t.id} | {t.errata_id} | {cells[0]} | {cells[1]} |")
    return "\n".join(lines)


def _write_outputs(out: Path, results: list[Result], tasks: list[Task]) -> str:
    (out / "results.json").write_text(
        json.dumps([asdict(r) for r in results], indent=2), encoding="utf-8"
    )
    summary = summarize(results, tasks)
    (out / "summary.md").write_text(summary + "\n", encoding="utf-8")
    return summary


def score_existing(out: Path, tasks: list[Task]) -> int:
    """Score answers that another runner saved as <task>-<condition>-<n>.md."""
    results: list[Result] = []
    by_id = {t.id: t for t in tasks}
    for path in sorted((out / "answers").glob("*.md")):
        stem, _, n = path.stem.rpartition("-")
        task_id, _, condition = stem.rpartition("-")
        if task_id not in by_id or condition not in ("with", "without"):
            print(f"skipping {path.name}: not <task>-<with|without>-<n>.md")
            continue
        verdict = check_answer(by_id[task_id].check, path.read_text(encoding="utf-8"))
        results.append(
            Result(
                task_id, condition, int(n), verdict.passed, verdict.reason, path.name
            )
        )
        print(f"{task_id} {condition} #{n}: {verdict.passed} ({verdict.reason})")
    if not results:
        print(f"no answers in {out / 'answers'}", file=sys.stderr)
        return 2
    print(
        _write_outputs(
            out, results, [t for t in tasks if t.id in {r.task for r in results}]
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--out", type=Path, default=Path("eval-results"))
    parser.add_argument("--task", action="append", help="run only these task ids")
    parser.add_argument("--cmd-with", help="agent command with mcu-errata-mcp")
    parser.add_argument("--cmd-without", help="agent command without mcu-errata-mcp")
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument(
        "--score-only",
        action="store_true",
        help="call no agent: score the answers already in <out>/answers",
    )
    args = parser.parse_args(argv)
    if args.score_only:
        return score_existing(args.out, load_tasks())
    if bool(args.cmd_with) != bool(args.cmd_without):
        parser.error("give both --cmd-with and --cmd-without, or neither")

    tasks = [t for t in load_tasks() if not args.task or t.id in args.task]
    (args.out / "answers").mkdir(parents=True, exist_ok=True)
    config = mcp_config(args.out / "mcp-mcu-errata-mcp.json")
    empty = args.out / "mcp-none.json"
    empty.write_text('{"mcpServers": {}}', encoding="utf-8")

    results: list[Result] = []
    for t in tasks:
        prompt = f"{t.prompt}\n\n{HINT}"
        for n in range(1, args.runs + 1):
            for condition in ("with", "without"):
                if args.cmd_with:
                    template = (
                        args.cmd_with if condition == "with" else args.cmd_without
                    )
                    cmd = shlex.split(template.format(mcp_config=config.resolve()))
                else:
                    cmd = claude_command(
                        condition == "with", config.resolve(), empty.resolve()
                    )
                try:
                    answer = run_agent(cmd, prompt, args.timeout)
                except AgentError as e:
                    print(
                        f"{t.id} {condition} #{n}: stopped, {e}\n"
                        f"No summary written; {len(results)} answers kept in "
                        f"{args.out / 'answers'}.",
                        file=sys.stderr,
                    )
                    return 3
                verdict: Verdict = check_answer(t.check, answer)
                name = f"{t.id}-{condition}-{n}.md"
                (args.out / "answers" / name).write_text(answer, encoding="utf-8")
                results.append(
                    Result(t.id, condition, n, verdict.passed, verdict.reason, name)
                )
                print(f"{t.id} {condition} #{n}: {verdict.passed} ({verdict.reason})")

    print(_write_outputs(args.out, results, tasks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
