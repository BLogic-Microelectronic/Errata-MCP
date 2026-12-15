"""The MCP eval set (evals/questions.yaml) still passes against the bundled data.

Runs the installed server over stdio, asks every question and compares with
the latest saved result in evals/results/: a question that passed there, or is
new since, must pass now.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _eval_module():
    spec = importlib.util.spec_from_file_location(
        "mcp_eval", ROOT / "evals" / "mcp_eval.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mcp_eval"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_eval_set_has_no_regressions():
    ev = _eval_module()
    questions = ev.load_questions()
    saved = ev.latest_result()
    assert saved is not None, (
        "no saved result in evals/results/; run mcp_eval.py run --save DATE"
    )
    result = ev.run(questions)
    assert result["questions"] == len(questions)
    assert ev.regressions(saved, result) == []


def test_score_reads_expectations():
    ev = _eval_module()
    q = {
        "id": "x",
        "tool": "search_errata",
        "expect": {"include": ["a"], "top": 1, "exclude": ["c"]},
    }
    good = ev.score(q, {"results": [{"id": "a"}, {"id": "b"}]}, None)
    assert good["passed"]
    late = ev.score(q, {"results": [{"id": "b"}, {"id": "a"}, {"id": "c"}]}, None)
    assert not late["passed"] and len(late["problems"]) == 2
    assert not ev.score(q, None, "unknown chip")["passed"]
    assert ev.score(
        {"id": "e", "tool": "get_errata", "expect": {"error": True}}, None, "boom"
    )["passed"]
