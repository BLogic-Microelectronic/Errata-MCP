"""importers/source_tables.py and the ST/TI table readers, on generated text.

No PDF or network: the tables are built as pdftotext -layout would print them.
"""

from __future__ import annotations

import importlib.util
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


source_tables = _load("source_tables", "importers/source_tables.py")
st_table = source_tables.st_table
ti_table = source_tables.ti_table

pytestmark = pytest.mark.skipif(
    not (DATA / "st").is_dir() or not (DATA / "ti").is_dir(),
    reason="data/st or data/ti missing",
)

LETTER = {"available": "A", "partial": "P", "none": "N"}


@pytest.fixture(scope="module")
def records():
    return source_tables.records_by_document(DATA)


@pytest.fixture(scope="module")
def manifest():
    m = source_tables.sources.load_manifest(ROOT / "sources")
    return {d["document_id"]: d for v in ("st", "ti") for d in m[v]}


def st_text(doc, records, change=None, drop=(), extra=()):
    """A Table 3 that agrees with the records, then Table 4 and section 2."""
    key = (doc["document_id"], str(doc["document_revision"]))
    columns = st_table.COLUMNS[key]
    part_columns = st_table.PART_COLUMNS.get(key)
    lines = [
        "                         Table 3. Summary of device limitations",
        "  Function   Section            Limitation              Status",
    ]
    for r in records:
        section = r.source.section
        if section in drop:
            continue
        status = r.workaround.status.value
        if part_columns:
            cells = [
                LETTER[status] if set(parts) <= set(r.part_numbers) else "-"
                for parts in part_columns
            ]
        else:
            cells = [
                LETTER[status]
                if any(v in r.affected_silicon_revisions for v in col)
                else "-"
                for col in columns
            ]
        partial = r.partially_affected_revisions or ()
        cells = [
            c + "/-" if any(v in partial for v in col) else c
            for c, col in zip(cells, columns)
        ]
        if change and change[0] == section:
            cells = change[1]
        lines.append(
            f"                  {section}    Some limitation title      {'    '.join(cells)}"
        )
        lines.append("                            that wraps to a second line")
    for section, cells in extra:
        lines.append(
            f"     SPI          {section}    An extra limitation        {'    '.join(cells)}"
        )
    lines += [
        "",
        "             Table 4. Summary of device documentation errata",
        "       TIM        2.99.1     A documentation erratum",
        "2           Description of device errata",
        "2.1.1       Some limitation title          A    A",
    ]
    return "\n".join(lines) + "\n"


def run_st(doc_id, manifest, records, **kw):
    doc = manifest[doc_id]
    report = source_tables.Report(doc_id)
    recs = [
        r for r in records[doc_id] if r.source.section != "2.3.10"
    ]  # ES096's row-less record
    source_tables.check_st(doc, recs, st_text(doc, recs, **kw), report)
    return report


# -- ST table reader ---------------------------------------------------------


def test_st_rows_cells_footnotes_and_table4_ignored():
    text = "\n".join(
        [
            "Table 3. Summary of device limitations",
            "                  Rev. A Rev. Z",
            "    System   2.2.22    HSI user trim is limited on some samples      -     N(1)",
            "                       Wrapped title over two",
            "             2.2.23                                                 A      A",
            "                       lines",
            "             2.2.24    Footnote mark after a space                   N (3)  -(4)",
            "page 2/45",
            "Table 3. Summary of device limitations",
            "     TIM     2.7.1    PWM re-enabled in mode A                       P      P",
            "Table 4. Summary of device documentation errata",
            "     TIM     2.7.2    TRGO and TRGO2 trigger output failure",
        ]
    )
    rows = st_table.limitations(text)
    assert rows == {
        "2.2.22": ["-", "N"],
        "2.2.23": ["A", "A"],
        "2.2.24": ["N", "-"],
        "2.7.1": ["P", "P"],
    }
    assert st_table.affected(["-", "N"], [["A"], ["Z"]]) == ["Z"]
    assert st_table.affected(["P", "-", "P"], [["Y", "W"], ["X"], ["T", "V"]]) == [
        "Y",
        "W",
        "T",
        "V",
    ]


def test_st_cells_fixed_within_a_revision():
    text = "\n".join(
        [
            "Table 3. Summary of device limitations",
            "    System   2.2.19    Fixed during revision Z     A    A/-    -      -",
            "             2.2.22    Fixed during revision X     N    N      N/-    -",
            "             2.2.35    Fixed during revision X     P    P      P/-    -",
        ]
    )
    rows = st_table.limitations(text)
    assert rows == {
        "2.2.19": ["A", "A/-", "-", "-"],
        "2.2.22": ["N", "N", "N/-", "-"],
        "2.2.35": ["P", "P", "P/-", "-"],
    }
    columns = [["A"], ["Z"], ["X"], ["W", "4"]]
    assert st_table.affected(rows["2.2.19"], columns) == ["A", "Z"]
    assert st_table.partly_affected(rows["2.2.19"], columns) == ["Z"]
    assert st_table.partly_affected(rows["2.2.22"], columns) == ["X"]
    assert [st_table.status_letter(c) for c in rows["2.2.35"] if c != "-"] == ["P"] * 3


def test_st_older_silicon_limitations_table():
    text = "\n".join(
        [
            "Table 3. Cortex-M4 core limitations and impact on microcontroller behavior",
            "Table 4. Summary of silicon limitations",
            "                Links to silicon limitations                       Revision Z",
            " Section 2.1: System limitations",
            "          Section 2.1.1: Wakeup sequence from Standby mode when using     A",
            "          more than one wakeup source",
            "          Section 2.1.2: Full JTAG configuration without NJTRST pin",
            "                                                                          A",
            "          cannot be used",
            "                                                                          N",
            "          Section 2.2.3: Injected queue of context not available",
            "          Section 2.2.4: Load multiple not supported                      P",
            " Section 2.4: SPI peripheral 2.4.1: SPI CRC may be corrupted        P",
            " limitations see Section 2.4.1 on page 9",
            " Section 2.5: I2C   2.5.4: Wrong behaviors related with MCU Stop      A",
            " peripheral         mode when wakeup from Stop mode by I2C",
            " limitations        2.5.5: Wakeup frame may not wake up from Stop",
            "                    if tHD(STA) is close to tsu(HSI)                  P",
            "2         STM32F334x4/x6/x8 silicon limitations",
            "2.1       System limitations",
            "2.1.1     Wakeup sequence from Standby mode when using more than one",
            "2.9.9     A heading that is not in the table                              A",
        ]
    )
    assert st_table.limitations(text) == {
        "2.1.1": ["A"],
        "2.1.2": ["A"],
        "2.2.3": ["N"],
        "2.2.4": ["P"],
        "2.4.1": ["P"],
        "2.5.4": ["A"],
        "2.5.5": ["P"],
    }


def test_every_cited_st_document_revision_has_columns(manifest):
    for doc_id, doc in manifest.items():
        if doc_id.startswith("ES"):
            assert (doc_id, str(doc["document_revision"])) in st_table.COLUMNS, doc_id


# -- ST records against Table 3 ----------------------------------------------


@pytest.mark.parametrize("doc_id", ["ES0182", "ES0392", "ES096", "ES0565", "ES0219", "ES0291"])
def test_st_records_match_a_table_built_from_them(doc_id, manifest, records):
    report = run_st(doc_id, manifest, records)
    assert report.problems == []


def test_st_wrong_revision_cell_is_reported(manifest, records):
    report = run_st(
        "ES0182",
        manifest,
        records,
        change=("2.1.1", ["-", "A", "A", "A", "A", "A", "A", "A"]),
    )
    assert any("2.1.1" in p and "affected revisions" in p for p in report.problems)


def test_st_missing_fixed_within_mark_is_reported(manifest, records):
    report = run_st(
        "ES0565", manifest, records, change=("2.2.19", ["A", "A", "-", "-"])
    )
    assert any("2.2.19" in p and "partly affected" in p for p in report.problems)
    report = run_st(
        "ES0565", manifest, records, change=("2.7.1", ["A", "A/-", "A", "A"])
    )
    assert any("2.7.1" in p and "partly affected" in p for p in report.problems)


def test_st_wrong_workaround_letter_is_reported(manifest, records):
    report = run_st("ES0182", manifest, records, change=("2.1.1", ["N"] * 8))
    assert any(
        "2.1.1" in p and "workaround status available" in p for p in report.problems
    )


def test_st_missing_and_extra_rows_are_reported(manifest, records):
    report = run_st(
        "ES0182", manifest, records, drop={"2.1.2"}, extra=[("2.30.1", ["A"] * 8)]
    )
    assert any("section 2.1.2 has no Table 3 row" in p for p in report.problems)
    assert "Table 3 row 2.30.1 has no record" in report.problems


def test_st_part_column_marked_but_not_named_is_reported(manifest, records):
    # ES0291 2.10.1 applies to STM32F070xB only.
    report = run_st("ES0291", manifest, records, change=("2.10.1", ["N", "N"]))
    assert any("2.10.1" in p and "no record names STM32F070x6" in p for p in report.problems)


def test_st_part_column_named_but_not_marked_is_reported(manifest, records):
    # ES0291 2.2.1 applies to both part groups.
    report = run_st("ES0291", manifest, records, change=("2.2.1", ["-", "A"]))
    assert any(
        "2.2.1" in p and "names STM32F070x6" in p and 'marks "-"' in p for p in report.problems
    )


def test_st_part_column_revisions_are_checked(manifest, records):
    # Dropping the STM32F070x6 column leaves revisions A and 1 unmarked.
    report = run_st("ES0291", manifest, records, change=("2.2.1", ["-", "A"]))
    assert any("2.2.1" in p and "affected revisions" in p for p in report.problems)


def test_st_short_row_is_reported(manifest, records):
    report = run_st("ES0182", manifest, records, change=("2.1.1", ["A", "A"]))
    assert "Table 3 row 2.1.1: read 2 status cells, expected 8" in report.problems


def test_st_document_revision_without_columns_is_reported(manifest, records):
    doc = dict(manifest["ES0182"], document_revision="20")
    report = source_tables.Report("ES0182")
    source_tables.check_st(doc, records["ES0182"], "", report)
    assert report.problems == [
        "no Table 3 columns are listed for ES0182 Rev 20 in importers/st/st_table.py"
    ]


# -- TI table reader ---------------------------------------------------------

TI_TABLE = """\
1 Functional Advisories
Advisories that affect the device operation, function, or parametrics.
✓ The check mark indicates that the issue is present in the specified revision.
                                                        Rev A (Prototype X-
                                     Errata Number                              Rev C      Rev D
                                                         Marked Products)
                                 ADC_ERR_06                       ✓               ✓          ✓
                                 ADC_ERR_10                       ✓               ✓
                                 RTC_ERR_01                                        ✓          ✓
                                 UART_ERR_02
3 Debug Only Advisories
✓ The check mark indicates that the issue is present in the specified revision.
    Errata Number                                                    Rev B, C, D
    GPIO_ERR_03                                                                                      ✓
    ADC_ERR_10                                                                                       ✓
6 Advisory Descriptions
ADC_ERR_99                 ADC Module      ✓
"""


def test_ti_marks_are_placed_by_column():
    table = ti_table.matrix(TI_TABLE)
    assert table.problems == []
    assert table.rows["ADC_ERR_06"] == ["A", "C", "D"]
    assert table.rows["ADC_ERR_10"] == ["A", "C"]
    assert table.rows["RTC_ERR_01"] == ["C", "D"]
    assert table.rows["UART_ERR_02"] == []
    # one column: the mark belongs to it however far right it was printed
    assert table.rows["GPIO_ERR_03"] == ["B", "C", "D"]
    # the first table wins; the second table's other marks are a note
    assert table.notes == [
        "ADC_ERR_10: a later table marks B, C, D; the first marks A, C"
    ]
    assert "ADC_ERR_99" not in table.rows  # advisory descriptions are not read


def test_ti_heading_split_over_two_lines():
    text = "\n".join(
        [
            "1 Functional Advisories",
            "                                                                     Rev B,",
            "                                       Errata Number",
            "                                                                      C, D",
            "                         ADC_ERR_05                                    ✓",
            "6 Advisory Descriptions",
        ]
    )
    assert ti_table.matrix(text).rows == {"ADC_ERR_05": ["B", "C", "D"]}


def test_ti_msp430_staggered_heading_and_ids():
    """MSP430 errata (SLAZ440): one "Rev X" per line above the heading, ids like BCL12."""
    lines = [
        "1 Functional Advisories",
        "\u2713 The check mark indicates that the issue is present in the specified revision.",
        "",
        "                          Rev C",
        "",
        "                                  Rev B",
        "",
        "                                          Rev A",
        "     Errata Number",
        "    BCL12                  \u2713       \u2713       \u2713",
        "    TAB22                  \u2713       \u2713",
        "    USCI40                                  \u2713",
        "MSP430 GNU Compiler (MSP430-GCC)",
        "5 Nomenclature, Package Symbolization, and Revision Identification",
        "    XOSC9                  \u2713       \u2713       \u2713",
    ]
    text = "\n".join(lines)
    table = ti_table.matrix(text)
    assert table.problems == []
    assert table.rows == {
        "BCL12": ["C", "B", "A"],  # in column order, as the document prints them
        "TAB22": ["C", "B"],
        "USCI40": ["A"],
    }


def test_ti_tm4c_matrix_with_x_marks():
    """Tiva C errata (SPMZ849): one matrix over pages, numbered revisions, X marks."""
    lines = [
        "                          Table 2. Advisory to Silicon Revision Matrix",
        "                                                                    Silicon",
        "   Advisory                                                       Revision(s)",
        "                       Advisory Title                               Affected",
        "   Number",
        "                                                                    6        7",
        "                                 ADC",
        "               Retriggering a Sample Sequencer Before it has",
        "    ADC#01                                                          X        X",
        "               Completed the Current Sequence",
        "    MEM#03     EEPROM Data May be Corrupted                         X",
        "    MEM#07     Soft Resets Should not be Asserted                            X",
        "                 Table 2. Advisory to Silicon Revision Matrix (continued)",
        "   Number      Advisory Title",
        "                                                                     6        7",
        "  SYSCTL#20    DID1 Register Incorrect                               X",
        "5         Known Design Exceptions to Functional Specifications",
        "    WDT#99     Not in the matrix                                    X        X",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {
        "ADC#01": ["6", "7"],
        "MEM#03": ["6"],
        "MEM#07": ["7"],
        "SYSCTL#20": ["6"],
    }


def _yes_row(module, title, marks):
    """One C2000 matrix line: module, title, then a mark under 0, A, B and C."""
    cells = "".join(f"{m:^7}" for m in marks)
    return f" {module:<16}{title:<62}{cells}".rstrip()


YES_HEAD = [
    "                                      Table 1-2. Advisories Matrix",
    "                                                                               SILICON REVISIONS",
    "    MODULE             DESCRIPTION",
    "                                                                                 0      A      B      C",
]


def test_ti_c2000_yes_matrix_with_wrapped_titles():
    """C2000 errata (SPRZ412): titles as keys, wrapped rows, dashes, pages."""
    lines = YES_HEAD + [
        _yes_row("", "Analog Trim of Some TMX Devices", ["Yes", "Yes", "Yes", ""]),
        _yes_row("ADC", "ADC: Interrupts may Stop if INTxCONT (Continue-to-Interrupt", ["Yes"] * 4),
        _yes_row("", "Mode) is not Set", []),
        _yes_row("Flash", "Flash: A Single-Bit ECC Error May Cause Endless Calls to Single-", ["Yes"] * 4),
        _yes_row("", "Bit-Error ISR", []),
        "SPRZ412N – DECEMBER 2013 – REVISED MAY 2024        TMS320F2837xD Silicon Errata     3",
        "Submit Document Feedback",
        "                                 Table 1-2. Advisories Matrix (continued)",
        "                                                                                 0      A      B      C",
        _yes_row("McBSP", "McBSP: McBSP Transmit in SPI Slave Mode", ["Yes", "Yes", "\u2013", "\u2013"]),
        "Submit Document Feedback",
        "Advisory    ADC: Not a matrix row                                        Yes",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {
        "Analog Trim of Some TMX Devices": ["0", "A", "B"],
        "ADC: Interrupts may Stop if INTxCONT (Continue-to-Interrupt Mode) is not Set": [
            "0", "A", "B", "C"
        ],
        "Flash: A Single-Bit ECC Error May Cause Endless Calls to Single-Bit-Error ISR": [
            "0", "A", "B", "C"
        ],
        "McBSP: McBSP Transmit in SPI Slave Mode": ["0", "A"],
    }


def test_ti_simplelink_matrix_keyed_by_advisory_id():
    """CC13xx/CC26xx errata (SWRZ080): no table number, ids as keys, "E/F" column."""
    lines = [
        "                                Advisories Matrix",
        "                                                                          SILICON",
        "                                                                         REVISIONS",
        "    MODULE               DESCRIPTION                                     AFFECTED",
        "                                                                           E/F",
        "    Radio     Advisory Radio_03 \u2014 LE 2M PHY Sensitivity vs Selectivity      Yes",
        "    CPU,      Advisory CPU_Sys_01 \u2014 The SysTick calibration value is       Yes",
        "    System    wrong when the CPU clock is divided",
        "    ADC       Advisory ADC_05 \u2014 Writing any value to ADCTRIG.START          Yes",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {
        "Radio_03": ["E", "F"],
        "CPU_Sys_01": ["E", "F"],
        "ADC_05": ["E", "F"],
    }


def test_ti_simplelink_matrix_with_numbered_advisories():
    """CC2640R2F errata (SWRZ085): "Table 1.", numbered advisories, "F, G" column."""
    lines = [
        "                         Table 1. Advisories Matrix",
        "                                                                     SILICON",
        "                                                                    REVISION",
        "    MODULE             DESCRIPTION                                 AFFECTED",
        "                                                                      F, G",
        "    SSI      Advisory 01 \u2014 Slave Mode Can Sample New TX Data        Yes",
        "             From SYSBUS Clock Domain",
        "    Clock    Advisory 03\u2014 Reading From Flash While Performing       Yes",
        "             Clock Switching",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {"Advisory 01": ["F", "G"], "Advisory 03": ["F", "G"]}


def test_ti_am13_matrix_with_ids_and_yes_no_marks():
    """AM13E230x errata (SLAZ778): "YES"/"NO" marks, the id in the module column."""
    lines = [
        "                         Table 1-1. Advisories Matrix",
        "                                                                     SILICON REVISIONS",
        "   MODULE IDENTIFIER           DESCRIPTION                               AFFECTED",
        "                                                                     0               A",
        "   ADC_ERR_01                  Degraded performance with fractional  YES              YES",
        "                               Synchronous wakeup sources are not",
        "   LFOSC_ERR_01                                                      YES               NO",
        "                               functioning as expected",
        "   XTAL_ERR_01                 External crystal interference         YES               NO",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {
        "ADC_ERR_01": ["0", "A"],
        "LFOSC_ERR_01": ["0"],
        "XTAL_ERR_01": ["0"],
    }


def test_ti_c2000_records_are_matched_by_their_titles(manifest, records):
    doc = manifest["SPRZ412"]
    recs = records["SPRZ412"]
    titles = ti_table.record_titles("SPRZ412")
    assert len(titles) == len(recs) == 59
    order = ["0", "A", "B", "C"]

    def text(change=None):
        lines = list(YES_HEAD)
        for r in recs:
            revs = (change or {}).get(r.id, r.affected_silicon_revisions)
            first_line, *more = textwrap.wrap(titles[r.id], 60, break_on_hyphens=False)
            lines.append(_yes_row("", first_line, ["Yes" if v in revs else "" for v in order]))
            lines += [_yes_row("", part, []) for part in more]
        return "\n".join(lines) + "\n"

    report = source_tables.Report("SPRZ412")
    source_tables.check_ti(doc, recs, text(), report)
    assert report.problems == []

    first = recs[0]
    report = source_tables.Report("SPRZ412")
    source_tables.check_ti(doc, recs, text({first.id: ["C"]}), report)
    assert any(first.id in p and "the table marks C" in p for p in report.problems)


# -- TI records against the tables -------------------------------------------


def ti_text(records, override=None, extra=()):
    lines = [
        "1 Functional Advisories",
        "           Errata Number            Rev A             Rev B",
    ]
    for r in records:
        revs = (
            override.get(r.vendor_ref, r.affected_silicon_revisions)
            if override
            else r.affected_silicon_revisions
        )
        a = "✓" if "A" in revs else " "
        b = "✓" if "B" in revs else " "
        lines.append(f"  {r.vendor_ref:<30}       {a}                 {b}")
    for ref, a, b in extra:
        lines.append(f"  {ref:<30}       {a}                 {b}")
    lines.append("7 Advisory Descriptions")
    return "\n".join(lines) + "\n"


def test_ti_records_match_and_differences_are_reported(manifest, records):
    doc = manifest["SLAZ771"]
    recs = records["SLAZ771"]
    report = source_tables.Report("SLAZ771")
    source_tables.check_ti(doc, recs, ti_text(recs), report)
    assert report.problems == []

    first = recs[0]
    other = ["B"] if list(first.affected_silicon_revisions) != ["B"] else ["A"]
    report = source_tables.Report("SLAZ771")
    source_tables.check_ti(
        doc,
        recs,
        ti_text(
            recs,
            {first.vendor_ref: other},
            extra=[("NEW_ERR_01", "✓", " "), ("GONE_ERR_01", " ", " ")],
        ),
        report,
    )
    assert any(
        first.vendor_ref in p and "the table marks" in p for p in report.problems
    )
    assert (
        "NEW_ERR_01 is marked for A in the table and has no record" in report.problems
    )
    assert not any(
        "GONE_ERR_01" in p for p in report.problems
    )  # no mark: no record needed


# -- files and command line --------------------------------------------------


def test_a_cached_file_with_another_sha256_is_not_used(tmp_path, manifest):
    doc = manifest["ES0182"]
    (tmp_path / f"ES0182-{doc['sha256'][:16]}.pdf").write_bytes(b"not the sheet")
    with pytest.raises(OSError, match="is not in"):
        source_tables.cached_pdf(doc, tmp_path, fetch=False)


def test_main_with_text_and_unreadable_documents(tmp_path, manifest, records, capsys):
    doc = manifest["ES0182"]
    good = tmp_path / "es0182.txt"
    good.write_text(st_text(doc, records["ES0182"]), encoding="utf-8")
    assert source_tables.main(["--only", "ES0182", "--text", f"ES0182={good}"]) == 0
    assert "ES0182: matches its summary table" in capsys.readouterr().out

    # no source for the document: an error when required ...
    assert source_tables.main(["--only", "ES0182"]) == 2
    # ... and only a warning when the change does not touch it
    reports = source_tables.run(DATA, None, False, {}, set(), {"ES0182"})
    assert reports[0].error and not reports[0].required


def test_ti_msp430_2019_erratasheet_headings():
    """Older MSP430 "Device Erratasheet" documents (SLAZ633S): "Errata Revision
    History" tables, ended by "5 Package Markings"."""
    lines = [
        "1 Functional Errata Revision History",
        "                                     Rev B    Rev A",
        "     Errata Number",
        "    ADC38                              \u2713        \u2713",
        "    PMM24                                       \u2713",
        "3 Debug only Errata Revision History",
        "                                     Rev B    Rev A",
        "     Errata Number",
        "    EEM19                              \u2713        \u2713",
        "5 Package Markings",
        "    XOSC9                              \u2713        \u2713",
    ]
    table = ti_table.matrix("\n".join(lines))
    assert table.problems == []
    assert table.rows == {"ADC38": ["B", "A"], "PMM24": ["A"], "EEM19": ["B", "A"]}


def test_ti_msp430_heading_far_above_errata_number():
    # SLAZ314AD prints its eight "Rev X" headings over 16 lines, some blank.
    head = [
        " " * 48 + "Rev G",
        " " * 24 + "Rev K",
        "",
        "",
        "",
        " " * 40 + "Rev H",
        "",
        "",
        "",
        "",
        " " * 32 + "Rev I",
        "",
        "",
        "",
        "",
        "",
        "     Errata Number",
    ]
    rows = [
        "    ADC42" + " " * 16 + "✓" + " " * 7 + "✓" + " " * 7 + "✓" + " " * 7 + "✓",
        "    ADC25" + " " * 24 + "✓" + " " * 7 + "✓" + " " * 7 + "✓",
    ]
    text = "\n".join(["1 Functional Advisories", *head, *rows, "", "Nomenclature, Package Symbolization"])
    m = ti_table.matrix(text)
    assert sorted(m.rows["ADC42"]) == ["G", "H", "I", "K"]
    assert sorted(m.rows["ADC25"]) == ["G", "H", "I"]
    assert not m.problems
