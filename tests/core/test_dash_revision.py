"""A revision named and marked '-' (SCHEMA_PROPOSALS.md P20), on fake data.

NXP's LPC errata sheets mark a part's initial revision with '-' in the
revision field of the package marking, then 'A', 'B', ...
"""

from __future__ import annotations

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import load_dataset, resolve_revision
from mcu_errata_mcp.core.tools import make_core_tools

from .test_v02 import errata_file, problems, record, revmap, write


@pytest.fixture
def lpc(tmp_path):
    revs = [("'-'", "-"), ("A", "A"), ("C", "C")]
    root = write(
        tmp_path,
        {
            "rev.yaml": revmap(["GIZMO"], revs),
            "errata.yaml": errata_file(
                record("acme-gizmo-adc-1", ["GIZMO"], ["-", "A"]),
                record("acme-gizmo-adc-2", ["GIZMO"], ["-"]),
                record("acme-gizmo-adc-3", ["GIZMO"], ["-", "A", "C"]),
            ),
        },
    )
    return load_dataset(root)


@pytest.mark.parametrize(
    "value,name", [("-", "-"), (" - ", "-"), ("A", "A"), ("rev C", "C")]
)
def test_dash_is_a_revision(lpc, value, name):
    chip = lpc.find_chip("GIZMO")
    assert resolve_revision(lpc, chip, value).name == name


@pytest.mark.parametrize("revision,count", [("-", 3), ("A", 2), ("C", 1)])
def test_get_errata_by_revision(lpc, revision, count):
    out = make_core_tools(lpc)["get_errata"](chip="GIZMO", silicon_revision=revision)
    assert out["count"] == count


def test_unknown_revision_lists_the_dash(lpc):
    with pytest.raises(ToolError, match="-, A, C"):
        make_core_tools(lpc)["get_errata"](chip="GIZMO", silicon_revision="B")


@pytest.mark.parametrize("name", ["'--'", "'-A'"])
def test_other_dash_names_are_still_refused(tmp_path, name):
    root = write(tmp_path, {"rev.yaml": revmap(["GIZMO"], [(name, "A")])})
    assert problems(root)
