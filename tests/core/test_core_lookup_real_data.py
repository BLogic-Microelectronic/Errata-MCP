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
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import build_server, load_dataset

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
        ("esp32s2", "ESP32-S2"),
        ("esp32c6", "ESP32-C6"),
        ("esp32h2", "ESP32-H2"),
        ("esp32p4", "ESP32-P4"),
        ("esp32c5", "ESP32-C5"),
        ("esp32c61", "ESP32-C61"),
        ("esp32s31", "ESP32-S31"),
        ("ESP32-S31", "ESP32-S31"),
        ("esp32c2", "ESP32-C2"),
        ("ESP32-C2", "ESP32-C2"),
        ("ESP8684", "ESP8684"),
        ("esp32", "ESP32"),
        ("ESP32-D0WD-V3", "ESP32"),
    ],
)
def test_esp_idf_target_names_find_their_series(server, query, series):
    out = call(server, chip=query)
    assert series in out["chip"]["part_numbers"]


@pytest.mark.parametrize("query", ["esp32c2", "ESP32-C2", "ESP8684"])
def test_esp32_c2_is_its_own_group(server, query):
    # The source files ESP32-C2 under the series name ESP8684; both names find
    # the C2 data, never the ESP32 errata.
    out = call(server, chip=query)
    assert out["chip"]["family"] == "esp32c2"
    assert {e["id"] for e in out["errata"]} == {
        "espressif-esp32c2-clock-40mhz-crystal-unreliable",
        "espressif-esp32c2-core-misaligned-load-store-pmp-fault",
        "espressif-esp32c2-rmt-false-mem-empty-full-async-clock",
    }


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
    assert call(server, chip="STM32F415RG", peripheral="ethernet")["count"] == 0
    assert (
        call(server, chip="STM32F417IG", peripheral="ethernet")["count"]
        == f407["count"]
    )


@pytest.mark.parametrize(
    ("rev_id", "label", "names"),
    [("0x100F", "Y or 4", ("Y", "4")), ("0x101F", "5 or 6", ("5", "6"))],
)
def test_shared_rev_id_answers_for_every_revision_it_can_mean(
    server, rev_id, label, names
):
    # ES0182 Rev 19 Table 2 gives Y and 4 one REV_ID, and 5 and 6 another. The
    # data lists the same errata for each pair, so the answer holds for both.
    out = call(server, chip="STM32F407VG", silicon_revision=rev_id)
    assert out["silicon_revision"] == label
    assert any(
        f"revisions {' and '.join(names)}" in n and "ES0182 Table 2" in n
        for n in out["notes"]
    )
    for name in names:
        assert (
            out["count"]
            == call(server, chip="STM32F407VG", silicon_revision=name)["count"]
        )


def test_unknown_revision_message_does_not_repeat_the_value(server):
    with pytest.raises(ToolError) as exc:
        asyncio.run(
            server.call_tool(
                "get_errata", {"chip": "esp32", "silicon_revision": "v9.9"}
            )
        )
    assert "(= v9.9)" not in str(exc.value)
    with pytest.raises(ToolError, match=r"'901 \(= v9.1\)'"):
        asyncio.run(
            server.call_tool("get_errata", {"chip": "esp32", "silicon_revision": 901})
        )


@pytest.mark.parametrize("query", ["STM32F4", "stm32f4", "STM32F4xx"])
def test_family_name_lists_its_chip_groups(query):
    from mcu_errata_mcp.core import FamilyNameError, load_dataset, resolve_chip

    ds = load_dataset()
    if not any(c.family == "stm32f4" for c in ds.chips()):
        pytest.skip("no STM32F4 data")
    with pytest.raises(FamilyNameError) as info:
        resolve_chip(ds, query)
    err = info.value
    assert err.family == "stm32f4"
    assert len(err.groups) > 1
    assert all(g.startswith("st/stm32f4/") for g in err.groups)
    assert str(err).startswith(f"unknown chip {query!r}: it names the stm32f4 family")


def test_ambiguous_chip_error_rejects_mismatched_device_ids():
    from mcu_errata_mcp.core import AmbiguousChipError

    with pytest.raises(ValueError):
        AmbiguousChipError("X", ["a", "b"], ["0x1"])


@pytest.mark.parametrize("value", ["ECO3", "eco 3", "ECO-V3", "rev ECO1"])
def test_eco_number_asks_for_the_vmx_revision(value):
    from mcu_errata_mcp.core import (
        EcoRevisionError,
        load_dataset,
        resolve_chip,
        resolve_revision,
    )

    ds = load_dataset()
    if not any(c.vendor == "espressif" for c in ds.chips()):
        pytest.skip("no Espressif data")
    chip = resolve_chip(ds, "ESP32")
    with pytest.raises(EcoRevisionError, match="ECO number"):
        resolve_revision(ds, chip, value)
    # vM.X text with an ECO word still reads the vM.X.
    assert resolve_revision(ds, chip, "ECO3 (revision v3.0)").name == "v3.0"
