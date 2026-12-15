"""The optional date_code field: package date codes an erratum is limited to.

ST gives some limitations only for parts with certain package date codes
(the manufacturing year and week printed on the chip). The field carries
that limit in a structured form, and the tools tell the agent to ask for the
date code when a record has one.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from mcu_errata_mcp.core import DataValidationError, load_dataset
from mcu_errata_mcp.core.tools import DATE_CODE_NOTE, make_core_tools
from mcu_errata_mcp.query import make_query_tools

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ERRATA_FILE = "acme/widget/errata-fake-es0001.yaml"

shipped = pytest.mark.skipif(
    not (DATA_DIR / "st").is_dir(), reason="shipped data not present"
)

EXPECTED = {
    "st-stm32l4-476-hsi-trim-limited": {"format": "YWW", "through": "609"},
    "st-stm32g4-431-pcrop-rdp-production-value": {
        "format": "YWW",
        "before": "944",
        "also": ["947"],
    },
    "st-stm32u0-073-083-vrefint-cal-not-programmed": {
        "format": "YWW",
        "from": "333",
        "through": "345",
        "note": "LQFP80, LQFP64, LQFP48 and UFQFPN48 packages only.",
    },
}


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DATA_DIR)


def _edit_first(data_dir: Path, date_code) -> list[str]:
    path = data_dir / ERRATA_FILE
    doc = yaml.safe_load(path.read_text())
    doc["records"][0]["date_code"] = date_code
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    with pytest.raises(DataValidationError) as exc:
        load_dataset(data_dir)
    return [p.message for p in exc.value.problems]


def test_fixture_record_takes_a_date_code(data_copy):
    path = data_copy / ERRATA_FILE
    doc = yaml.safe_load(path.read_text())
    doc["records"][0]["date_code"] = {
        "format": "YWW",
        "before": "621",
        "note": "Test note.",
    }
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    record = load_dataset(data_copy).records[0]
    assert record.date_code is not None
    assert record.date_code.to_dict() == {
        "format": "YWW",
        "before": "621",
        "note": "Test note.",
    }


@pytest.mark.parametrize(
    ("date_code", "message"),
    [
        ({"format": "YWW"}, "exactly one of before and through"),
        (
            {"format": "YWW", "before": "621", "through": "700"},
            "exactly one of before and through",
        ),
        ({"format": "YWW", "from": "333", "before": "345"}, "from needs through"),
    ],
)
def test_bad_date_code_is_rejected(data_copy, date_code, message):
    assert any(message in m for m in _edit_first(data_copy, date_code))


def test_date_code_must_be_digits(data_copy):
    problems = _edit_first(data_copy, {"format": "YWW", "before": "6x1"})
    assert problems


@shipped
def test_st_records_carry_their_date_codes(dataset):
    by_id = {r.id: r for r in dataset.records}
    for record_id, expected in EXPECTED.items():
        assert by_id[record_id].date_code.to_dict() == expected
    assert sum(1 for r in dataset.records if r.date_code is not None) == 18


@shipped
def test_get_errata_tells_the_agent_to_ask_for_the_date_code(dataset):
    out = make_core_tools(dataset)["get_errata"](chip="STM32L476RG")
    assert DATE_CODE_NOTE in out["notes"]
    hsi = next(e for e in out["errata"] if e["id"] == "st-stm32l4-476-hsi-trim-limited")
    assert hsi["date_code"]["through"] == "609"


@shipped
def test_check_before_coding_shows_the_date_code(dataset):
    out = make_query_tools(dataset)["check_before_coding"](
        chip="STM32L476RG", peripheral="clock"
    )
    assert DATE_CODE_NOTE in out["notes"]
    hsi = next(e for e in out["errata"] if e["id"] == "st-stm32l4-476-hsi-trim-limited")
    assert hsi["date_code"] == {"format": "YWW", "through": "609"}


@shipped
def test_chip_without_date_codes_gets_no_note(dataset):
    out = make_core_tools(dataset)["get_errata"](chip="STM32F407VG")
    assert DATE_CODE_NOTE not in out.get("notes", [])
