"""id_encoding: build_code_letter (SCHEMA_PROPOSALS.md P14), on fake data."""

from __future__ import annotations

import asyncio

import pytest
from errata_guard.core import build_server, load_dataset, normalize_id_value
from errata_guard.core.loader import build_code_letter
from mcp.server.mcpserver.exceptions import ToolError

from .test_v02 import errata_file, problems, record, revmap, write

ENC = "id_encoding: build_code_letter\n"


@pytest.mark.parametrize(
    "value",
    [
        "F",
        "f",
        "F00",
        "Fx0",
        "F0",
        "QIAA-F00",
        "QIAAF0",
        "QIAA-Fx0",
        "nRF52840-QIAA-F0",
        "N52840 QIAA F0",
        "AAF0",
        "0x41414630",
        0x41414630,
        0x30464141,  # the same word read with the other byte order
    ],
)
def test_build_code_forms_give_the_letter(value):
    assert build_code_letter(value) == "f"
    assert normalize_id_value(value, "build_code_letter") == "f"


@pytest.mark.parametrize(
    "value", ["", "AB", "0x1234", 0x1000, "F000X", "QI-F0", -1, 2**33]
)
def test_other_values_give_none(value):
    assert build_code_letter(value) is None


@pytest.fixture
def widget(tmp_path):
    revs = [("'1'", "C"), ("'2'", "D"), ("'3'", "F")]
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(["GIZMO"], revs, extra=ENC),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-1", ["GIZMO"], ["1", "2", "3"]),
                record("acme-gizmo-adc-2", ["GIZMO"], ["1"]),
            ),
        },
    )
    return load_dataset(root)


@pytest.mark.parametrize(
    "value,name",
    [
        ("3", "3"),
        ("rev 2", "2"),
        ("F", "3"),
        ("QIAA-D00", "2"),
        ("AAC0", "1"),
        (0x41414630, "3"),
    ],
)
def test_revision_found_from_a_build_code(widget, value, name):
    from errata_guard.core import resolve_revision

    chip = widget.find_chip("GIZMO")
    assert resolve_revision(widget, chip, value).name == name


def test_get_errata_by_marking(widget):
    server, _ = build_server(widget, extensions=[])
    out = asyncio.run(
        server.call_tool(
            "get_errata", {"chip": "GIZMO", "silicon_revision": "QIAA-C00"}
        )
    )
    text = str(out)
    assert "acme-gizmo-adc-2" in text
    out = asyncio.run(
        server.call_tool(
            "get_errata", {"chip": "GIZMO", "silicon_revision": "QIAA-F00"}
        )
    )
    assert "acme-gizmo-adc-2" not in str(out)
    with pytest.raises(ToolError, match="unknown silicon revision"):
        asyncio.run(
            server.call_tool(
                "get_errata", {"chip": "GIZMO", "silicon_revision": "QIAA-E00"}
            )
        )


@pytest.mark.parametrize("bad", ["F0", "f", "0x46"])
def test_id_value_must_be_one_letter(tmp_path, bad):
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [("'3'", bad)], extra=ENC)})
    found = problems(root)
    assert any(
        "must be one upper-case letter" in p
        or "not valid under any of the given schemas" in p
        for p in found
    ), found


def test_letters_are_unique(tmp_path):
    root = write(
        tmp_path,
        {"rev.yaml": revmap(["GIZMO"], [("'2'", "F"), ("'3'", "F")], extra=ENC)},
    )
    assert any("same value as revision '2'" in p for p in problems(root))
