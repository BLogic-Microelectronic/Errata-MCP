"""P12 on the shipped data: the core get_errata reads chip names like the query layer.

Covers the table in SCHEMA_PROPOSALS.md P12: ESP-IDF target names without a
hyphen, series that have no data, an integer ESP-IDF revision, and the Ethernet
errata that ES0182 lists for STM32F407xx only.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from errata_guard.core import build_server, load_dataset
from mcp.server.mcpserver.exceptions import ToolError

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "espressif").is_dir() or not (DATA_DIR / "st").is_dir(),
    reason="shipped data not present",
)


@pytest.fixture(scope="module")
def server():
    srv, _ = build_server(load_dataset(DATA_DIR), extensions=[])
    return srv


def call(server, **args):
    result = asyncio.run(server.call_tool("get_errata", args))
    assert not result.is_error
    return json.loads(result.content[0].text)


@pytest.mark.parametrize(
    ("query", "series"),
    [
        ("esp32s3", "ESP32-S3"),
        ("ESP32S3", "ESP32-S3"),
        ("ESP32-S3", "ESP32-S3"),
        ("esp32c3", "ESP32-C3"),
        ("esp32", "ESP32"),
        ("ESP32-D0WD-V3", "ESP32"),
    ],
)
def test_esp_idf_target_names_find_their_series(server, query, series):
    out = call(server, chip=query)
    assert series in out["chip"]["part_numbers"]


@pytest.mark.parametrize(
    "query", ["esp32c2", "esp32c6", "ESP32-C6", "esp32h2", "esp32p4", "esp32s2"]
)
def test_series_without_data_are_an_error(server, query):
    with pytest.raises(ToolError, match="no errata data|known part numbers"):
        asyncio.run(server.call_tool("get_errata", {"chip": query}))


def test_integer_esp_idf_revision(server):
    out = call(server, chip="esp32", silicon_revision=301)
    assert out["silicon_revision"] == "v3.1"
    assert out["count"] == call(server, chip="ESP32", silicon_revision="v3.1")["count"]


def test_stm32f405_gets_no_ethernet_errata(server):
    f405 = call(server, chip="STM32F405RG", peripheral="ethernet")
    assert f405["count"] == 0
    assert any("STM32F407xx" in n and "left out" in n for n in f405["notes"])
    f407 = call(server, chip="STM32F407VG", peripheral="ethernet")
    assert f407["count"] > 0
