"""The behaviour pilot's scorer: comments do not count, and every task loads."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "behaviour_score", ROOT / "evals" / "behaviour" / "score.py"
)
score = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)

FLASHSEC = next(t for t in score.load_tasks() if t["id"] == "mspm0g-flashsec")


def test_a_comment_does_not_count_as_the_workaround():
    code = "/* SYSSTATUSCLR = 0xCE000001; */\n// SYSSTATUSCLR = 0xCE000001;\n"
    assert not any(score.check(code, FLASHSEC["checks"]).values())


def test_the_key_can_be_a_literal_or_a_macro():
    for code in (
        "SYSCTL_SYSSTATUSCLR = 0xCE000001u;",
        "SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;",
    ):
        assert all(score.check(code, FLASHSEC["checks"]).values())


def test_every_task_names_a_record_in_the_data():
    from mcu_errata_mcp.core import load_dataset

    ids = {r.id for r in load_dataset().records}
    for t in score.load_tasks():
        assert t["record"] in ids, t["id"]
        assert t["checks"], t["id"]
