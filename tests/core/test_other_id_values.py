"""other_id_values on a revision (SCHEMA_PROPOSALS.md P15), on fake data.

Modelled on Nordic nRF52810, whose revision 1 is build code A, B or C
depending on the package, while revisions 2 and 3 are D and E.
"""

from __future__ import annotations

import pytest
from errata_guard.core import load_dataset, resolve_revision

from .test_v02 import SOURCE, errata_file, problems, record, write


def revmap(revisions: str, encoding: str = "build_code_letter") -> str:
    return (
        'schema_version: "0.2"\nkind: revision_map\nvendor: acme\nfamily: gizmo\n'
        f'part_numbers: ["GIZMO"]\nid_encoding: {encoding}\n'
        "id_source: {location: FAKE_EFUSE, field: REV}\n"
        f"revisions:\n{revisions}{SOURCE}"
    )


REVS = (
    "  - {name: '1', id_value: A, other_id_values: [B, C]}\n"
    "  - {name: '2', id_value: D}\n"
    "  - {name: '3', id_value: E}\n"
)


@pytest.fixture
def gizmo(tmp_path):
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(REVS),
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
        ("A", "1"),
        ("QFAA-B00", "1"),
        ("QCAA-C10", "1"),
        ("AAB0", "1"),
        ("QFAA-D00", "2"),
        ("E", "3"),
        ("1", "1"),
    ],
)
def test_each_value_reads_as_its_revision(gizmo, value, name):
    chip = gizmo.find_chip("GIZMO")
    assert resolve_revision(gizmo, chip, value).name == name
    if not value.isdigit():
        assert [r.name for r in gizmo.revisions_for_id_value(chip, value)] == [name]


def test_to_dict_lists_other_values(gizmo):
    chip = gizmo.find_chip("GIZMO")
    first, second = chip.revisions[0].to_dict(), chip.revisions[1].to_dict()
    assert first["other_id_values"] == ["B", "C"]
    assert "other_id_values" not in second


@pytest.mark.parametrize(
    "revisions,expected",
    [
        (
            (
                "  - {name: '1', id_value: A, other_id_values: [D]}\n"
                "  - {name: '2', id_value: D}\n"
            ),
            "/revisions/1/id_value same value as revision '1'",
        ),
        (
            "  - {name: '1', id_value: A, other_id_values: [A]}\n",
            "/revisions/0/other_id_values/0 same value as revision '1'",
        ),
        (
            "  - {name: '1', id_value: A, other_id_values: ['0x10']}\n",
            "/revisions/0/other_id_values/0 must be one upper-case letter",
        ),
    ],
)
def test_bad_values_are_reported(tmp_path, revisions, expected):
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(revisions),
            "errata.yaml": errata_file(record("acme-gizmo-adc-1", ["GIZMO"], ["1"])),
        },
    )
    assert any(p.startswith(expected) for p in problems(root)), problems(root)


def test_other_values_need_an_id_value(tmp_path):
    revs = "  - {name: '1', id_value: null, other_id_values: [B]}\n"
    text = revmap(revs).replace(
        "revisions:\n", "unverified_fields: [revisions]\nrevisions:\n"
    )
    root = write(
        tmp_path,
        {
            "rev.yaml": text,
            "errata.yaml": errata_file(record("acme-gizmo-adc-1", ["GIZMO"], ["1"])),
        },
    )
    assert any("other_id_values needs an id_value" in p for p in problems(root))
