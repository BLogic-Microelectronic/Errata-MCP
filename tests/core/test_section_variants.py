"""importers/ti/section_variants.py: the erratum section is cut from layout text."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _module():
    spec = importlib.util.spec_from_file_location(
        "section_variants", ROOT / "importers" / "ti" / "section_variants.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TEXT = """\
  PMM11       PMM Module ......................................... 12
  PMM11       PMM Module
  Category    Functional
  Description The DCO exceeds the programmed frequency
              running over
16   MSP430F6720 Microcontroller   SLAZ338AF - OCTOBER 2012 - REVISED MAY 2021
\f              4 MHz, 7 MHz at core voltage levels 0 and 1.
  Workaround  Wait 32 or 48 cycles.
  PMM12       PMM Module
  Description Something else.
"""


def test_section_skips_contents_and_footers_and_stops_at_next_erratum():
    lines = _module().section(TEXT, "PMM11")
    assert lines[0].startswith("PMM11")
    assert "....." not in " ".join(lines)
    assert not any("SLAZ338" in x for x in lines)
    assert "4 MHz, 7 MHz at core voltage levels 0 and 1." in lines
    assert lines[-1] == "Workaround  Wait 32 or 48 cycles."


def test_missing_section_gives_nothing():
    assert _module().section(TEXT, "CPU22") == []
