"""The data loader uses PyYAML's C parser when it is there, and reads the same data."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from mcu_errata_mcp.core import loader

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_loader_uses_libyaml_when_available():
    if not yaml.__with_libyaml__:
        pytest.skip("PyYAML built without libyaml")
    assert issubclass(loader._DataLoader, yaml.CSafeLoader)


def test_c_and_python_parsers_read_the_same_objects():
    class PyLoader(yaml.SafeLoader):
        pass

    PyLoader.yaml_implicit_resolvers = loader._DataLoader.yaml_implicit_resolvers
    files = sorted(DATA_DIR.rglob("*.yaml"))[:8]
    if not files:
        pytest.skip("shipped data not present")
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert yaml.load(text, Loader=loader._DataLoader) == yaml.load(
            text, Loader=PyLoader
        ), f
    # Dates stay strings, as the schema expects.
    doc = yaml.load("date: 2026-10-30\n", Loader=loader._DataLoader)
    assert doc == {"date": "2026-10-30"}
