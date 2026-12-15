"""Long answers on the shipped data stay readable for an agent.

A full get_errata answer for a chip with 158 errata ran to about 30,000 tokens,
and an unknown chip used to list every known part number. Both now point the
agent at a narrower call instead.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import build_server, load_dataset
from mcu_errata_mcp.core.tools import SHORT_ENTRIES_ABOVE

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "st").is_dir(), reason="shipped data not present"
)


@pytest.fixture(scope="module")
def server():
    srv, _ = build_server(load_dataset(DATA_DIR), extensions=[])
    return srv


def call(server, tool, **args):
    return asyncio.run(server.call_tool(tool, args))


def errata(server, **args):
    result = call(server, "get_errata", **args)
    assert not result.is_error
    return json.loads(result.content[0].text)


def test_many_errata_without_peripheral_get_short_entries(server):
    out = errata(server, chip="STM32H743ZI")
    assert out["count"] > SHORT_ENTRIES_ABOVE
    assert len(out["errata"]) == out["count"]
    entry = out["errata"][0]
    assert {"id", "title", "peripheral", "section", "workaround_status"} <= entry.keys()
    assert "workaround" not in entry and "source_url" not in entry
    assert sum(out["by_peripheral"].values()) == out["count"]
    assert [d["document_id"] for d in out["documents"]] == ["ES0392"]
    assert all(d["url"].startswith("https://") and d["date"] for d in out["documents"])
    assert any("peripheral=" in n for n in out["notes"])


def test_short_answer_is_much_smaller_than_full_entries(server):
    short = errata(server, chip="STM32H743ZI")
    full = sum(
        len(json.dumps(errata(server, chip="STM32H743ZI", peripheral=p)["errata"]))
        for p in short["by_peripheral"]
    )
    assert len(json.dumps(short["errata"])) < full / 2


def test_peripheral_filter_keeps_full_entries(server):
    out = errata(server, chip="STM32H743ZI", peripheral="usart")
    assert out["errata"] and all(
        "workaround" in e or "source_url" in e for e in out["errata"]
    )
    assert "by_peripheral" not in out


def test_few_errata_keep_full_entries(server):
    out = errata(server, chip="ESP32-S3")
    assert out["count"] <= SHORT_ENTRIES_ABOVE
    assert all("source_url" in e for e in out["errata"])
    assert "by_peripheral" not in out


def test_short_entries_keep_ids_for_get_workaround(server):
    out = errata(server, chip="STM32F407VGT6")
    result = call(server, "get_workaround", errata_id=out["errata"][0]["id"])
    assert not result.is_error


def unknown_chip_message(server, chip):
    with pytest.raises(ToolError) as exc:
        call(server, "get_errata", chip=chip)
    return str(exc.value)


def test_unknown_chip_lists_only_close_part_numbers(server):
    # STM32H723ZG became known with ES0491; STM32H744ZI is not an ST part number.
    text = unknown_chip_message(server, "STM32H744ZI")
    assert "STM32H743xI" in text and "list_chips" in text
    assert "ESP32" not in text and "nRF52" not in text


def test_unknown_chip_with_no_close_name_points_to_list_chips(server):
    text = unknown_chip_message(server, "ACME9000")
    assert "no known part number starts like it" in text and "list_chips" in text
