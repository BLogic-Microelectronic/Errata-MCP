"""Package-marking revisions of two letters (SCHEMA_PROPOSALS.md P24), on fake data.

TI's MSP430F13x and F14x errata sheets have revision columns L, M, N, O, Q,
S, AA, AB, AD and AE, read from the package marking.
"""

from __future__ import annotations

import pytest
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

from .test_v02 import errata_file, problems, record, revmap, write


@pytest.fixture
def msp(tmp_path):
    revs = [("L", "L"), ("S", "S"), ("AA", "AA"), ("AE", "AE")]
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(["GIZMO"], revs),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-1", ["GIZMO"], ["L", "S", "AA", "AE"]),
                record("acme-gizmo-adc-2", ["GIZMO"], ["AE"]),
                record("acme-gizmo-adc-3", ["GIZMO"], ["L", "S"]),
            ),
        },
    )
    return load_dataset(root)


@pytest.mark.parametrize(
    "value,name", [("AA", "AA"), ("ae", "AE"), ("rev AE", "AE"), ("S", "S")]
)
def test_two_letters_are_a_revision(msp, value, name):
    chip = msp.find_chip("GIZMO")
    assert resolve_revision(msp, chip, value).name == name


@pytest.mark.parametrize("revision,count", [("L", 2), ("AA", 1), ("AE", 2)])
def test_get_errata_by_revision(msp, revision, count):
    out = make_core_tools(msp)["get_errata"](chip="GIZMO", silicon_revision=revision)
    assert out["count"] == count


@pytest.mark.parametrize("value", ["AAA", "Aa", "A1"])
def test_other_values_are_still_refused(tmp_path, value):
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [("X", value)])})
    assert problems(root)
