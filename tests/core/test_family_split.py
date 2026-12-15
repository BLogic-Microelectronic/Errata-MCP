"""One family, several revision maps split by device id (ROADMAP section 2), on fake data.

Modelled on STM32F401xB/C (DEV_ID 0x423) and STM32F401xD/E (DEV_ID 0x433):
two errata sheets, one part-number prefix.
"""

from __future__ import annotations

import pytest
from mcu_errata_mcp.core import AmbiguousChipError, UnknownChipError, load_dataset
from mcu_errata_mcp.core.resolve import resolve_chip
from mcu_errata_mcp.core.tools import make_core_tools

from .test_v02 import SOURCE, errata_file, record, write


def revmap(parts: str, device_id: str) -> str:
    return (
        'schema_version: "0.2"\nkind: revision_map\nvendor: acme\nfamily: gizmo\n'
        f'part_numbers: {parts}\ndevice_id: "{device_id}"\n'
        "id_source: {location: FAKE_IDCODE, field: REV_ID}\n"
        "revisions:\n  - {name: A, id_value: '0x1000'}\n  - {name: Z, id_value: '0x1001'}\n"
        f"{SOURCE}"
    )


@pytest.fixture
def split(tmp_path):
    root = write(
        tmp_path,
        {
            "rev-bc.yaml": revmap('["GZ401xB", "GZ401xC"]', "0x423"),
            "rev-de.yaml": revmap('["GZ401xD", "GZ401xE"]', "0x433"),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-bc", ["GZ401xB", "GZ401xC"], ["A"]),
                record("acme-gizmo-adc-de-1", ["GZ401xD", "GZ401xE"], ["A", "Z"]),
                record("acme-gizmo-adc-de-2", ["GZ401xE"], ["Z"]),
            ),
        },
    )
    return load_dataset(root)


@pytest.mark.parametrize(
    ("part", "group"),
    [
        ("GZ401CCU6", "GZ401xB,GZ401xC"),
        ("GZ401RBT6", "GZ401xB,GZ401xC"),
        ("GZ401RE", "GZ401xD,GZ401xE"),
    ],
)
def test_part_number_picks_its_map(split, part, group):
    assert split.find_chip(part).key == f"acme/gizmo/{group}"
    assert resolve_chip(split, part).key == f"acme/gizmo/{group}"


def test_records_stay_with_their_map(split):
    tools = make_core_tools(split)
    assert [e["id"] for e in tools["get_errata"](chip="GZ401CC")["errata"]] == [
        "acme-gizmo-adc-bc"
    ]
    ids = {e["id"] for e in tools["get_errata"](chip="GZ401VE")["errata"]}
    assert ids == {"acme-gizmo-adc-de-1", "acme-gizmo-adc-de-2"}


def test_short_name_is_ambiguous_and_names_device_ids(split):
    with pytest.raises(AmbiguousChipError) as exc:
        resolve_chip(split, "GZ401")
    assert exc.value.device_ids == ["0x423", "0x433"]
    assert "device id 0x423" in str(exc.value)
    assert "device id read from the chip" in str(exc.value)
    with pytest.raises(AmbiguousChipError) as exc:
        split.find_chip("GZ401")
    assert exc.value.device_ids == ["0x423", "0x433"]


@pytest.mark.parametrize(
    "query", ["0x433", "0X0433", "DEV_ID 0x433", "device id: 0x433"]
)
def test_device_id_picks_the_group(split, query):
    assert resolve_chip(split, query).part_numbers == ("GZ401xD", "GZ401xE")


def test_unknown_device_id(split):
    with pytest.raises(UnknownChipError):
        resolve_chip(split, "0x999")


def test_ambiguous_message_without_device_ids():
    exc = AmbiguousChipError("X", ["a", "b"])
    assert exc.device_ids == [None, None]
    assert str(exc) == "part number 'X' matches several chip groups: a, b"
