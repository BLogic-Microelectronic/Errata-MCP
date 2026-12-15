"""Ask the MCP server a fixed set of questions and score the answers.

Each question in ``evals/questions.yaml`` names a tool, its arguments and the
errata ids the answer must (or must not) contain. The server is started the
way a client starts it (``python -m mcu_errata_mcp.core.server`` over stdio, on
the bundled data), so the eval covers the protocol, the extension loading and
JSON serialisation as well as the ranking.

    # run the set and print a summary
    uv run python evals/mcp_eval.py run
    # run it and keep the result in evals/results/<date>.json
    uv run python evals/mcp_eval.py run --save 2026-12-15
    # add generated questions (seeded) to the set
    uv run python evals/mcp_eval.py generate --seed 20261215 --per-vendor 4

``tests/query/test_mcp_eval.py`` runs the set and fails when a question that
passed in the latest saved result fails now.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
QUESTIONS = ROOT / "questions.yaml"
RESULTS = ROOT / "results"
TOOLS = (
    "check_before_coding",
    "search_errata",
    "get_errata",
    "get_workaround",
    "list_chips",
)


def load_questions(path: Path = QUESTIONS) -> list[dict[str, Any]]:
    questions = yaml.safe_load(path.read_text())["questions"]
    seen: set[str] = set()
    for q in questions:
        if q["id"] in seen:
            raise ValueError(f"duplicate question id {q['id']}")
        seen.add(q["id"])
        if q["tool"] not in TOOLS:
            raise ValueError(f"{q['id']}: unknown tool {q['tool']}")
    return questions


def answer_ids(tool: str, answer: dict[str, Any]) -> list[str]:
    """The errata ids an answer returns, in the order the server ranked them."""
    if tool == "search_errata":
        return [r["id"] for r in answer.get("results", [])]
    if tool in ("check_before_coding", "get_errata"):
        return [e["id"] for e in answer.get("errata", [])]
    if tool == "get_workaround":
        return [answer["id"]] if "id" in answer else []
    return []


def score(
    question: dict[str, Any], answer: dict[str, Any] | None, error: str | None
) -> dict[str, Any]:
    """Whether one answer meets the question's expectations, and why not."""
    expect = question.get("expect", {})
    tool = question["tool"]
    out: dict[str, Any] = {"id": question["id"], "passed": True, "problems": []}
    if expect.get("error"):
        if error is None:
            out["problems"].append("expected an error, got an answer")
        out["passed"] = not out["problems"]
        return out
    if error is not None:
        out["problems"].append(f"error: {error[:200]}")
        out["passed"] = False
        return out
    assert answer is not None
    ids = answer_ids(tool, answer)
    out["count"] = len(ids)
    out["chars"] = len(json.dumps(answer))
    top = expect.get("top")
    ranks = {}
    for rid in expect.get("include", []):
        if rid not in ids:
            out["problems"].append(f"missing {rid}")
            continue
        ranks[rid] = ids.index(rid) + 1
        if top and ranks[rid] > top:
            out["problems"].append(f"{rid} at rank {ranks[rid]}, wanted top {top}")
    if ranks:
        out["ranks"] = ranks
    for rid in expect.get("exclude", []):
        if rid in ids:
            out["problems"].append(f"{rid} should not be listed")
    if tool == "list_chips":
        chips = {p for c in answer.get("chips", []) for p in c.get("part_numbers", [])}
        for name in expect.get("chips", []):
            if name not in chips:
                out["problems"].append(f"chip {name} not listed")
    if "min_count" in expect and len(ids) < expect["min_count"]:
        out["problems"].append(
            f"{len(ids)} results, wanted at least {expect['min_count']}"
        )
    out["passed"] = not out["problems"]
    return out


async def _ask_all(
    questions: list[dict[str, Any]], data_dir: Path | None
) -> tuple[float, list[dict[str, Any]]]:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    args = ["-m", "mcu_errata_mcp.core.server"]
    if data_dir is not None:
        args += ["--data-dir", str(data_dir)]
    params = StdioServerParameters(command=sys.executable, args=args)
    started = time.monotonic()
    results = []
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        startup = time.monotonic() - started
        for q in questions:
            t0 = time.monotonic()
            res = await session.call_tool(q["tool"], q.get("args", {}))
            took = time.monotonic() - t0
            text = res.content[0].text if res.content else ""
            if res.is_error:
                scored = score(q, None, text)
            else:
                scored = score(q, json.loads(text), None)
            scored["seconds"] = round(took, 3)
            results.append(scored)
    return startup, results


def run(
    questions: list[dict[str, Any]], data_dir: Path | None = None
) -> dict[str, Any]:
    startup, results = asyncio.run(_ask_all(questions, data_dir))
    passed = sum(r["passed"] for r in results)
    by_tool: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    tool_of = {q["id"]: q["tool"] for q in questions}
    for r in results:
        by_tool[tool_of[r["id"]]][0] += r["passed"]
        by_tool[tool_of[r["id"]]][1] += 1
    return {
        "questions": len(results),
        "passed": passed,
        "by_tool": {
            t: {"passed": p, "questions": n} for t, (p, n) in sorted(by_tool.items())
        },
        "startup_seconds": round(startup, 2),
        "results": results,
    }


def latest_result() -> dict[str, Any] | None:
    files = sorted(RESULTS.glob("*.json"))
    return json.loads(files[-1].read_text()) if files else None


def regressions(old: dict[str, Any] | None, new: dict[str, Any]) -> list[str]:
    """Questions that fail in ``new`` and did not fail in ``old``.

    A question that failed in the saved result may still fail (it is a known
    gap, kept visible in the result file); one that passed, or is new, must pass.
    """
    failed_before = {
        r["id"] for r in (old or {"results": []})["results"] if not r["passed"]
    }
    return [
        f"{r['id']}: {'; '.join(r['problems'])}"
        for r in new["results"]
        if not r["passed"] and r["id"] not in failed_before
    ]


def generate(seed: int, per_vendor: int) -> list[dict[str, Any]]:
    """Seeded questions built from the records themselves.

    For each picked record: a lookup by its vendor reference, or document and
    section where it has none (must be the first result), a check_before_coding for its chip and peripheral (must be listed),
    and, when the record names the revision that fixed it, a get_errata at that
    revision with the peripheral (must not be listed).
    """
    from mcu_errata_mcp.core import load_dataset

    ds = load_dataset()
    rng = random.Random(seed)
    by_vendor: dict[str, list[Any]] = defaultdict(list)
    for r in ds.records:
        by_vendor[r.vendor].append(r)
    out: list[dict[str, Any]] = []
    for vendor in sorted(by_vendor):
        records = sorted(by_vendor[vendor], key=lambda r: r.id)
        for r in rng.sample(records, min(per_vendor, len(records))):
            chip = r.part_numbers[0]
            ref = r.vendor_ref or f"{r.source.document_id} {r.source.section}"
            out.append(
                {
                    "id": f"gen-ref-{r.id}",
                    "ask": f"What is {ref} on {chip}?",
                    "tool": "search_errata",
                    "args": {"query": ref, "chip": chip},
                    "expect": {"include": [r.id], "top": 1},
                }
            )
            out.append(
                {
                    "id": f"gen-check-{r.id}",
                    "ask": f"I am writing {r.peripheral} code for {chip}; what should I watch for?",
                    "tool": "check_before_coding",
                    "args": {"chip": chip, "peripheral": r.peripheral},
                    "expect": {"include": [r.id]},
                }
            )
            if (
                r.fixed_in_revision
                and r.fixed_in_revision not in r.affected_silicon_revisions
            ):
                out.append(
                    {
                        "id": f"gen-fixed-{r.id}",
                        "ask": f"Does {ref} still apply to {chip} revision {r.fixed_in_revision}?",
                        "tool": "get_errata",
                        "args": {
                            "chip": chip,
                            "silicon_revision": r.fixed_in_revision,
                            "peripheral": r.peripheral,
                        },
                        "expect": {"exclude": [r.id]},
                    }
                )
    return out


def _print_summary(result: dict[str, Any]) -> None:
    print(
        f"{result['passed']}/{result['questions']} passed, server start {result['startup_seconds']} s"
    )
    for tool, c in result["by_tool"].items():
        print(f"  {tool}: {c['passed']}/{c['questions']}")
    for r in result["results"]:
        if not r["passed"]:
            print(f"- {r['id']}: {'; '.join(r['problems'])}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="ask every question and score the answers")
    r.add_argument("--save", metavar="DATE", help="write evals/results/DATE.json")
    r.add_argument("--data-dir", type=Path)
    g = sub.add_parser("generate", help="append seeded questions to questions.yaml")
    g.add_argument("--seed", type=int, required=True)
    g.add_argument("--per-vendor", type=int, default=4)
    args = ap.parse_args(argv)

    if args.cmd == "generate":
        doc = (
            yaml.safe_load(QUESTIONS.read_text())
            if QUESTIONS.exists()
            else {"questions": []}
        )
        have = {q["id"] for q in doc["questions"]}
        new = [q for q in generate(args.seed, args.per_vendor) if q["id"] not in have]
        doc["questions"] += new
        header = (
            "".join(
                l for l in QUESTIONS.read_text().splitlines(True) if l.startswith("#")
            )
            if QUESTIONS.exists()
            else ""
        )
        QUESTIONS.write_text(
            header + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100)
        )
        print(f"added {len(new)} questions")
        return 0

    result = run(load_questions(), args.data_dir)
    _print_summary(result)
    if args.save:
        RESULTS.mkdir(exist_ok=True)
        result = {"date": args.save, **result}
        (RESULTS / f"{args.save}.json").write_text(
            json.dumps(result, indent=1, sort_keys=False) + "\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
