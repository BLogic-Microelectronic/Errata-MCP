"""id_encoding: build_code_letter (SCHEMA_PROPOSALS.md P14), on fake data."""

from __future__ import annotations

import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import build_server, load_dataset, normalize_id_value
from mcu_errata_mcp.core.loader import build_code_letter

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
    from mcu_errata_mcp.core import resolve_revision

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


@pytest.fixture
def shared(tmp_path):
    """P19: two revisions with one build-code letter (nRF9160 B0A and B1A)."""
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(["GIZMO"], [("'1'", "B"), ("'2'", "B")], extra=ENC),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-1", ["GIZMO"], ["1", "2"]),
                record("acme-gizmo-adc-2", ["GIZMO"], ["1"]),
            ),
        },
    )
    return root


def test_letters_may_be_shared(shared):
    dataset = load_dataset(shared)
    chip = dataset.find_chip("GIZMO")
    assert [r.name for r in dataset.revisions_for_id_value(chip, "SICA-B1A")] == ["1", "2"]
    assert dataset.resolve_revision(chip, "B") is None


def test_shared_letter_asks_for_the_name(shared):
    server, _ = build_server(load_dataset(shared), extensions=[])
    with pytest.raises(ToolError, match="revisions 1 and 2 the same value"):
        asyncio.run(
            server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": "SICA-B0A"})
        )
    out = asyncio.run(server.call_tool("get_errata", {"chip": "GIZMO", "silicon_revision": "1"}))
    assert "acme-gizmo-adc-2" in str(out)


def test_full_marking_as_alias_names_one_revision(tmp_path):
    from mcu_errata_mcp.core import resolve_revision

    from .test_other_id_values import revmap as revmap_text

    revs = (
        "  - {name: '1', id_value: B, aliases: [SICA-B0A]}\n"
        "  - {name: '2', id_value: B, aliases: [SICA-B1A, SIBA-B1A]}\n"
    )
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap_text(revs),
            "errata.yaml": errata_file(record("acme-gizmo-adc-1", ["GIZMO"], ["1", "2"])),
        },
    )
    dataset = load_dataset(root)
    chip = dataset.find_chip("GIZMO")
    assert resolve_revision(dataset, chip, "SIBA-B1A").name == "2"
    assert resolve_revision(dataset, chip, "sica-b0a").name == "1"
