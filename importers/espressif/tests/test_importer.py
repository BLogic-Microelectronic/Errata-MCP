"""Tests for the Espressif errata importer.

The source tree built here is FAKE: invented errata text and numbers shaped like
espressif/esp-chip-errata, for exercising the parser only. Never copy it into data/.

Run with: uv run pytest importers/espressif/tests
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import esp_errata_import as imp

# --------------------------------------------------------------------------- #
# A fake source tree (one target: esp32c3)
# --------------------------------------------------------------------------- #

LBCF = """\
documents:
    - document_name: ESP32-C3 Series SoC Errata
      doc_id: 1
      chip_series: ESP32-C3
      version: v1.0
      revision_date: 2025-01-02
      language: en
      document_link: https://docs.example.com/errata/en/latest/esp32c3/index.html
"""

CONF = """\
ESP32C3_DOCS = ['01-chip-identification/esp32c3/*.rst',
                '02-errata-summary/esp32c3-errata-summary.rst',
                '03-errata-description/esp32c3/*.rst',
                '03-errata-description/shared/fake-shared.rst',
                ]
idf_target_to_chip_series = {'esp32c3': 'ESP32-C3', 'esp32c31': 'ESP32-C31'}
"""

HISTORY = """\
.. list-table:: Revision History
   :header-rows: 1

   * - Date
     - Version
     - Release Notes
   * - 2025-01-02
     - v1.0
     - First release
"""

EFUSE = """\
- FAKE_REG_A[25:24]
- FAKE_REG_B[20:18]

.. flat-table:: Chip Revision Identification by eFuse Bits
   :header-rows: 2

   * - :rspan:`1`
     - :rspan:`1` eFuse Bit
     - :cspan:`1` Chip Revision
   * - v0.0
     - v1.1
   * - Major Number
     - FAKE_REG_A[24]
     - 0
     - 1
"""

SUMMARY = """\
.. flat-table:: Errata summary
   :header-rows: 2

   * - :rspan:`1` Category
     - :rspan:`1` Errata No.
     - :rspan:`1` Descriptions
     - :cspan:`1` Affected Revisions
   * - v0.0
     - v1.1
   * - :rspan:`1` Fake ADC
     - ADC-1
     - :doc:`/03-errata-description/esp32c3/fake-adc`
     - Y
     -
   * - ADC-2
     - :doc:`/03-errata-description/shared/fake-shared`
     - Y
     - Y*
"""

FAKE_ADC = """\
[ADC-1] Fake ADC Problem
~~~~~~~~~~~~~~~~~~~~~~~~

.. only:: esp32c3

   .. tags::

      v0.0

Description
^^^^^^^^^^^

Invented text.

Workarounds
^^^^^^^^^^^

Invented workaround.

Solution
^^^^^^^^

Fixed in chip revision :bdg-success:`v1.1`.
"""

FAKE_SHARED = """\
[ADC-2] Fake Shared Problem
~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. only:: esp32s3

   .. tags::

      v0.0

.. only:: esp32c3

   .. tags::

      v0.0, v1.1

Description
^^^^^^^^^^^

Invented text.

Solution
^^^^^^^^

.. only:: esp32s3

   :bdg-warning:`No fix` scheduled.

.. only:: not esp32s3

   This issue has been fixed in some batches of chip revision :bdg-success:`v1.1`.
"""


def _editorial_entry(slug: str, sha: str) -> dict:
    return {
        "reviewed_source": sha,
        "slug": slug,
        "peripheral": "adc",
        "title": "Fake title for tests",
        "description_summary": "Invented summary used only by the importer tests.",
        "trigger_conditions": ["Fake condition"],
        "workaround": {"status": "available", "summary": "Fake workaround."},
        "detectability": "static",
    }


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    src = tmp_path / "esp-chip-errata"
    en = src / "docs" / "en"
    files = {
        src / ".lbcf.yml": LBCF,
        src / "docs" / "conf_common.py": CONF,
        en / "revision-history" / "esp32c3-revision-history.rst": HISTORY,
        en
        / "01-chip-identification"
        / "esp32c3"
        / "efuse-field-identification.rst": EFUSE,
        en / "02-errata-summary" / "esp32c3-errata-summary.rst": SUMMARY,
        en / "03-errata-description" / "esp32c3" / "fake-adc.rst": FAKE_ADC,
        en / "03-errata-description" / "shared" / "fake-shared.rst": FAKE_SHARED,
    }
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    editorial = tmp_path / "editorial"
    editorial.mkdir()
    monkeypatch.setattr(imp, "EDITORIAL_DIR", editorial)
    monkeypatch.setattr(imp, "TARGETS", {"esp32c3": ("esp32c3", "ESP32-C3")})

    def sha(key: str) -> str:
        import hashlib

        return hashlib.sha256(
            (en / "03-errata-description" / f"{key}.rst").read_bytes()
        ).hexdigest()

    def write_editorial(entries: dict) -> None:
        (editorial / "esp32c3.yaml").write_text(
            yaml.safe_dump(entries, sort_keys=False), encoding="utf-8"
        )

    return src, tmp_path / "data", sha, write_editorial


PARTIAL_NOTE = "Only some invented batches of v1.1 are affected (test fixture)."


def _full_editorial(sha) -> dict:
    shared = _editorial_entry("fake-two", sha("shared/fake-shared"))
    shared["partially_affected_note"] = PARTIAL_NOTE
    return {
        "esp32c3/fake-adc": _editorial_entry("fake-one", sha("esp32c3/fake-adc")),
        "shared/fake-shared": shared,
    }


# --------------------------------------------------------------------------- #
# Unit tests
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "expr,target,expected",
    [
        ("esp32", "esp32", True),
        ("esp32", "esp32s3", False),
        ("not esp32h2 and not esp32p4", "esp32c3", True),
        ("esp32h2 or esp32p4", "esp32p4", True),
        ("esp32s31 or esp32p4 or esp32s3", "esp32", False),
    ],
)
def test_eval_only(expr, target, expected):
    assert imp.eval_only(expr, target) is expected


def test_eval_only_rejects_unknown_tokens():
    with pytest.raises(imp.ImportErrorReport):
        imp.eval_only("__import__('os')", "esp32")


def test_select_for_target_keeps_only_matching_blocks():
    text = textwrap.dedent(
        """\
        Intro
        .. only:: esp32c3

            For C3.

        .. only:: esp32s3

            For S3.
        Outro"""
    )
    out = imp.select_for_target(text, "esp32c3")
    assert "For C3." in out and "For S3." not in out and "Outro" in out


@pytest.mark.parametrize(
    "solution,expected",
    [
        (":bdg-warning:`No fix` scheduled.", (None, "no_fix")),
        ("To be fixed in the :bdg-warning:`next chip revision`.", (None, "pending")),
        ("Fixed in chip revision :bdg-success:`v3.0`.", ("v3.0", "fixed")),
        (
            "Fixed in chip revision :bdg-success:`v1.0`. .. note:: Some note.",
            ("v1.0", "fixed"),
        ),
        (
            "Fixed in chip revision :bdg-success:`v1.0` by pulling pin 24 up by default.",
            ("v1.0", "fixed"),
        ),
        ("Fixed in chip revision :bdg-success:`v1.0` but not for X.", (None, "unknown")),
        (
            "This issue has been fixed in some batches of chip revision :bdg-success:`v0.2`.",
            (None, "partial_batches"),
        ),
        (
            "This issue is automatically worked around in ESP-IDF v4.3 and newer.",
            (None, "software"),
        ),
        ("", (None, "unknown")),
        ("Something else entirely.", (None, "unknown")),
    ],
)
def test_classify_solution(solution, expected):
    assert imp.classify_solution(solution) == expected


def test_record_id_drops_underscores():
    assert imp.record_id("esp32s3", "usb_otg", "x-y") == "espressif-esp32s3-usbotg-x-y"


# --------------------------------------------------------------------------- #
# Parsing the fake tree
# --------------------------------------------------------------------------- #


def test_summary_parses_rowspans_and_partial_marks(env):
    src, *_ = env
    cols, rows = imp.parse_summary(src, "esp32c3")
    assert cols == ["v0.0", "v1.1"]
    assert rows["esp32c3/fake-adc"].affected == ["v0.0"]
    assert rows["esp32c3/fake-adc"].category == "Fake ADC"
    shared = rows["shared/fake-shared"]
    assert shared.category == "Fake ADC" and shared.vendor_ref == "ADC-2"
    assert shared.affected == ["v0.0", "v1.1"] and shared.partial == ["v1.1"]


def test_erratum_reads_target_specific_tags_and_solution(env):
    src, *_ = env
    e = imp.parse_erratum(src, "shared/fake-shared", "esp32c3")
    assert e.vendor_ref == "ADC-2"
    assert e.affected == ["v0.0", "v1.1"]
    assert (e.fixed_in, e.fix_kind) == (None, "partial_batches")
    assert imp.parse_erratum(src, "esp32c3/fake-adc", "esp32c3").fixed_in == "v1.1"


def test_errata_files_expands_globs(env):
    src, *_ = env
    assert imp.errata_files(src, "esp32c3") == [
        "esp32c3/fake-adc",
        "shared/fake-shared",
    ]


def test_tags_and_summary_must_agree(env):
    src, _data, sha, write_editorial = env
    path = src / "docs" / "en" / "03-errata-description" / "esp32c3" / "fake-adc.rst"
    path.write_text(
        FAKE_ADC.replace("      v0.0\n", "      v0.0, v1.1\n", 1), encoding="utf-8"
    )
    write_editorial(_full_editorial(sha))
    with pytest.raises(imp.ImportErrorReport, match="differ from summary"):
        imp.build_target(src, imp.read_documents(src)["esp32c3"])


def test_revision_history_must_match_lbcf(env):
    src, *_ = env
    (src / ".lbcf.yml").write_text(LBCF.replace("v1.0", "v1.1"), encoding="utf-8")
    with pytest.raises(imp.ImportErrorReport, match="revision history"):
        imp.read_documents(src)


# --------------------------------------------------------------------------- #
# End to end: write, re-run, diff, stale, missing
# --------------------------------------------------------------------------- #


def test_write_then_rerun_is_unchanged(env, capsys):
    src, data, sha, write_editorial = env
    write_editorial(_full_editorial(sha))
    assert imp.run(src, data, ["esp32c3"], write=True, allow_stale=False) == 0
    errata = yaml.safe_load(
        (
            data / "espressif" / "esp32c3" / "errata-esp-chip-errata-esp32c3.yaml"
        ).read_text()
    )
    by_id = {r["id"]: r for r in errata["records"]}
    one = by_id["espressif-esp32c3-adc-fake-one"]
    assert one["fixed_in_revision"] == "v1.1"
    assert one["source"]["document_revision"] == "v1.0"
    assert one["source"]["url"].endswith(
        "/esp32c3/03-errata-description/esp32c3/fake-adc.html"
    )
    assert one["source"]["section"] == "ADC-1" and one["part_numbers"] == ["ESP32-C3"]
    revmap = yaml.safe_load(
        (data / "espressif" / "esp32c3" / "revisions-esp32c3.yaml").read_text()
    )
    assert [r["name"] for r in revmap["revisions"]] == ["v0.0", "v1.1"]

    assert (
        revmap["schema_version"] == "0.2" and revmap["id_encoding"] == "major_minor_mxx"
    )
    # ESP32-C31 starts with "ESP32-C3" but is a different series with its own errata.
    assert revmap["excluded_part_prefixes"] == ["ESP32-C31"]
    two = by_id["espressif-esp32c3-adc-fake-two"]
    assert two["partially_affected_revisions"] == ["v1.1"]
    assert two["partially_affected_note"] == PARTIAL_NOTE
    # A temporary source tree is not a git checkout: no commit, so no archive link.
    assert "archive_url" not in one["source"]

    capsys.readouterr()
    assert imp.run(src, data, ["esp32c3"], write=False, allow_stale=False) == 0
    assert "0 new, 0 changed, 0 removed, 2 unchanged" in capsys.readouterr().out


def test_partial_revision_without_note_needs_a_human(env, capsys):
    src, data, sha, write_editorial = env
    entries = _full_editorial(sha)
    del entries["shared/fake-shared"]["partially_affected_note"]
    write_editorial(entries)
    assert imp.run(src, data, ["esp32c3"], write=False, allow_stale=False) == 1
    assert "NEEDS NOTE shared/fake-shared [ADC-2]" in capsys.readouterr().out


def test_archive_url_points_at_the_pinned_commit(env):
    src, _data, sha, write_editorial = env
    write_editorial(_full_editorial(sha))
    result = imp.build_target(src, imp.read_documents(src)["esp32c3"], "a" * 40)
    one = next(
        r
        for r in result.errata_doc["records"]
        if r["id"] == "espressif-esp32c3-adc-fake-one"
    )
    assert one["source"]["archive_url"] == (
        "https://github.com/espressif/esp-chip-errata/blob/"
        + "a" * 40
        + "/docs/en/03-errata-description/esp32c3/fake-adc.rst"
    )


def test_chip_series_include_lbcf_base_filter(env):
    # A document filed under one product name but covering a series with
    # another name (like "ESP32-C2 (ESP8684)") adds both names.
    src, *_ = env
    (src / ".lbcf.yml").write_text(
        LBCF
        + """\
    - document_name: ESP32-C3X (FK8000) Series SoC Errata
      doc_id: 2
      chip_series: FK8000
      soc_series_base_filter: ESP32-C3X
      version: v1.0
      revision_date: 2025-01-02
      language: en
      document_link: https://docs.example.com/errata/en/latest/esp32c3x/index.html
""",
        encoding="utf-8",
    )
    series = imp.chip_series(src)
    assert {"ESP32-C3", "ESP32-C31", "ESP32-C3X"} <= set(series)
    assert imp.excluded_prefixes("ESP32-C3", series) == ["ESP32-C31", "ESP32-C3X"]


@pytest.mark.parametrize(
    ("series", "all_series", "expected"),
    [
        (
            "ESP32",
            ["ESP32", "ESP32-S3", "ESP32-S31", "ESP32-C3"],
            ["ESP32-C3", "ESP32-S3"],
        ),
        ("ESP32-S3", ["ESP32", "ESP32-S3", "ESP32-S31"], ["ESP32-S31"]),
        ("ESP32-C3", ["ESP32", "ESP32-C3"], []),
    ],
)
def test_excluded_prefixes_are_minimal(series, all_series, expected):
    assert imp.excluded_prefixes(series, all_series) == expected


def test_source_change_is_reported_as_stale_and_changed(env, capsys):
    src, data, sha, write_editorial = env
    write_editorial(_full_editorial(sha))
    imp.run(src, data, ["esp32c3"], write=True, allow_stale=False)

    # Vendor marks the fake ADC erratum as also affecting v1.1 and drops the fix.
    adc = src / "docs" / "en" / "03-errata-description" / "esp32c3" / "fake-adc.rst"
    adc.write_text(
        FAKE_ADC.replace("      v0.0\n", "      v0.0, v1.1\n", 1).replace(
            "Fixed in chip revision :bdg-success:`v1.1`.",
            ":bdg-warning:`No fix` scheduled.",
        ),
        encoding="utf-8",
    )
    summary = src / "docs" / "en" / "02-errata-summary" / "esp32c3-errata-summary.rst"
    summary.write_text(
        SUMMARY.replace("     - Y\n     -\n", "     - Y\n     - Y\n", 1),
        encoding="utf-8",
    )

    capsys.readouterr()
    assert imp.run(src, data, ["esp32c3"], write=False, allow_stale=False) == 1
    out = capsys.readouterr().out
    assert (
        "CHANGED  espressif-esp32c3-adc-fake-one: affected_silicon_revisions, fixed_in_revision"
        in out
    )
    assert "STALE    esp32c3/fake-adc" in out
    assert imp.run(src, data, ["esp32c3"], write=False, allow_stale=True) == 0


def test_new_source_without_editorial_and_removed_record(env, capsys):
    src, data, sha, write_editorial = env
    write_editorial(_full_editorial(sha))
    imp.run(src, data, ["esp32c3"], write=True, allow_stale=False)

    # Editorial for the shared erratum disappears: its record is reported removed,
    # and the source is reported as missing an editorial entry.
    write_editorial(
        {"esp32c3/fake-adc": _editorial_entry("fake-one", sha("esp32c3/fake-adc"))}
    )
    capsys.readouterr()
    assert imp.run(src, data, ["esp32c3"], write=False, allow_stale=False) == 1
    out = capsys.readouterr().out
    assert "REMOVED  espressif-esp32c3-adc-fake-two" in out
    assert "MISSING EDITORIAL shared/fake-shared [ADC-2]" in out


def test_orphan_editorial_entry_is_reported(env, capsys):
    src, data, sha, write_editorial = env
    entries = _full_editorial(sha)
    entries["esp32c3/gone"] = _editorial_entry("gone", "0" * 64)
    write_editorial(entries)
    assert imp.run(src, data, ["esp32c3"], write=False, allow_stale=False) == 1
    assert "ORPHAN   editorial entry esp32c3/gone" in capsys.readouterr().out


def test_stamp_updates_only_that_entry(env):
    _src, _data, sha, write_editorial = env
    entries = _full_editorial(sha)
    entries["esp32c3/fake-adc"]["reviewed_source"] = "old"
    write_editorial(entries)
    imp.stamp("esp32c3", "esp32c3/fake-adc", sha("esp32c3/fake-adc"))
    after = yaml.safe_load((imp.EDITORIAL_DIR / "esp32c3.yaml").read_text())
    assert after["esp32c3/fake-adc"]["reviewed_source"] == sha("esp32c3/fake-adc")
    assert after["shared/fake-shared"]["reviewed_source"] == sha("shared/fake-shared")


def test_bad_editorial_entry_is_rejected(env):
    _src, _data, sha, write_editorial = env
    entries = _full_editorial(sha)
    entries["esp32c3/fake-adc"]["detectability"] = "maybe"
    write_editorial(entries)
    with pytest.raises(imp.ImportErrorReport, match="detectability"):
        imp.load_editorial("esp32c3")


@pytest.mark.parametrize(
    ("field", "value", "match"),
    [
        ("peripheral", "twai", "synonym; use .can."),
        ("impact", "explodes", "impact"),
    ],
)
def test_editorial_vocabulary_is_checked(env, field, value, match):
    _src, _data, sha, write_editorial = env
    entries = _full_editorial(sha)
    entries["esp32c3/fake-adc"][field] = value
    write_editorial(entries)
    with pytest.raises(imp.ImportErrorReport, match=match):
        imp.load_editorial("esp32c3")


def test_written_fake_data_passes_core_validation(env):
    """The importer's output must load with the core loader (schema + cross-file rules)."""
    from mcu_errata_mcp.core import load_dataset

    src, data, sha, write_editorial = env
    write_editorial(_full_editorial(sha))
    imp.run(src, data, ["esp32c3"], write=True, allow_stale=False)
    ds = load_dataset(data)
    assert len(ds.records) == 2 and len(ds.revision_maps) == 1


def test_fetch_clones_into_a_temporary_source(env, monkeypatch, capsys):
    """--fetch hands a fresh clone to the normal report (git itself is faked)."""
    import shutil
    import subprocess

    src, data, sha, write_editorial = env
    write_editorial(_full_editorial(sha))
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[:2] == ["git", "clone"]:
            shutil.copytree(src, cmd[-1])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        raise subprocess.CalledProcessError(1, cmd)  # rev-parse: not a git checkout

    monkeypatch.setattr(imp.subprocess, "run", fake_run)
    code = imp.main(["--fetch", "v1", "--target", "esp32c3", "--data-dir", str(data)])
    out = capsys.readouterr().out
    assert code == 0  # report only; both records are new
    assert calls[0][:6] == ["git", "clone", "--quiet", "--depth", "1", "--branch"]
    assert calls[0][6] == "v1" and calls[0][7] == imp.UPSTREAM_URL
    assert "fetched" in out and "2 new" in out


def test_fetch_failure_is_reported(monkeypatch, capsys):
    import subprocess

    def fail(cmd, **kwargs):
        raise subprocess.CalledProcessError(
            128, cmd, "", "fatal: Remote branch nope not found"
        )

    monkeypatch.setattr(imp.subprocess, "run", fail)
    assert imp.main(["--fetch", "nope"]) == 2
    assert "could not clone" in capsys.readouterr().err


def test_source_or_fetch_is_required():
    with pytest.raises(SystemExit):
        imp.main([])
