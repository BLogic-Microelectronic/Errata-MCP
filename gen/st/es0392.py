"""ES0392 (STM32H742xI/G, STM32H743xI/G, STM32H750xB, STM32H753xI) records from
ES0392 Rev 16 (2026-10-30), read section by section from the PDF on 2026-12-13.
Writes the data files."""

import os

import yaml

exec(open("gen/st/es0392_r.py").read())  # defines R

COLS = [["Y", "W"], ["X"], ["V", "T", "4", "5", "6"]]  # Table 3 columns
REVS = ["Y", "W", "X", "V", "T", "4", "5", "6"]  # Table 2 order (V before T)
PARTS = [
    "STM32H742xI",
    "STM32H742xG",
    "STM32H743xI",
    "STM32H743xG",
    "STM32H750xB",
    "STM32H753xI",
]
DATE = "2026-10-30"  # revision history, revision 16
SRC = dict(
    document_id="ES0392",
    document_revision="16",
    title="STM32H742xI/G, STM32H743xI/G, STM32H750xB, STM32H753xI device errata",
    url="https://www.st.com/resource/en/errata_sheet/es0392-stm32h742xig-stm32h743xig-stm32h750xb-stm32h753xi-device-errata-stmicroelectronics.pdf",
)
ST = {"A": "available", "P": "partial", "N": "none"}
PREFIX = "st-stm32h7-743"
STATUS = {}
for line in open("gen/st/es0392_table3.txt"):
    if line.strip():
        sec, st = line.split()[:2]
        STATUS[sec] = st
# Sections whose text names fewer revisions than Table 3 marks.
REV_UNVERIFIED = {"2.2.21", "2.2.22"}


def build():
    out = []
    for sec, per, slug, title, summ, trig, wa, det, imp, tags in R:
        st = STATUS[sec]
        assert len(st) == 3, sec
        revs = [rv for col, s in zip(COLS, st) if s != "-" for rv in col]
        revs = [rv for rv in REVS if rv in revs]
        stat = {s for s in st if s != "-"}
        assert len(stat) == 1, sec
        rec = dict(
            id=f"{PREFIX}-{slug}",
            vendor="st",
            family="stm32h7",
            part_numbers=PARTS,
            affected_silicon_revisions=revs,
            fixed_in_revision=None,
            peripheral=per,
            title=title,
            description_summary=summ,
            trigger_conditions=trig,
        )
        if imp:
            rec["impact"] = imp
        w = dict(status=ST[stat.pop()])
        if wa:
            w["summary"] = wa
        rec["workaround"] = w
        rec["detectability"] = det
        rec["source"] = dict(SRC, date=DATE, section=sec)
        if sec in REV_UNVERIFIED:
            rec["unverified_fields"] = ["affected_silicon_revisions"]
        rec["tags"] = tags
        out.append(rec)
    out.sort(key=lambda r: tuple(int(x) for x in r["source"]["section"].split(".")))
    return out


HEAD = """# STM32H742xI/G, STM32H743xI/G, STM32H750xB and STM32H753xI errata from ST
# ES0392 Rev 16 (2026-10-30).
# Summaries are our own words; read the cited section before relying on them.
# Affected revisions and workaround status come from Table 3, whose columns group
# revisions as "Y, W", "X" and "T, V, 4, 5, 6"; a record lists every revision of
# each column that Table 3 marks. Table 2 gives all four lines the same revisions.
# The sheet does not limit sections to some lines, so peripherals that only some
# lines have (for example HASH on STM32H750xB and STM32H753xI) still name all of them.
# Sections 2.2.21 and 2.2.22 name fewer revisions in their text than Table 3
# marks; their revision lists follow Table 3 and are marked unverified.
# Sections 2.13.1 and 2.26.22 have an empty description in Rev 16; their
# summaries come from the title and workaround.
# Documentation errata (Table 4) have no record.
"""

REVMAP = """# Silicon revisions of STM32H742xI/G, STM32H743xI/G, STM32H750xB and STM32H753xI,
# from ES0392 Rev 16, Table 2 ("Device variants"), which gives all four lines one
# set of revisions.
#
# Table 2 gives one REV_ID to several markings: Y and W read 0x1003, and T, 4, 5
# and 6 read 0x2007. A REV_ID read from the chip cannot tell these revisions
# apart; the package marking can (Table 2, note 1). The DEV_ID of this group is
# not set here: no ST document read for this file states it.
schema_version: "0.2"
kind: revision_map
vendor: st
family: stm32h7
part_numbers: [STM32H742xI, STM32H742xG, STM32H743xI, STM32H743xG, STM32H750xB, STM32H753xI]
id_source:
  location: DBGMCU_IDCODE
  field: REV_ID
  notes: REV_ID is bits 15:0 of DBGMCU_IDCODE (ES0392 Table 2, note 2).
revisions:
  - name: "Y"
    id_value: "0x1003"
    notes: Same REV_ID as revision W (ES0392 Table 2); the package marking tells them apart.
  - name: W
    id_value: "0x1003"
    notes: Same REV_ID as revision Y (ES0392 Table 2); the package marking tells them apart.
  - name: X
    id_value: "0x2001"
  - name: V
    id_value: "0x2003"
  - name: T
    id_value: "0x2007"
    notes: Same REV_ID as revisions 4, 5 and 6 (ES0392 Table 2); the package marking tells them apart.
  - name: "4"
    id_value: "0x2007"
    notes: Same REV_ID as revisions T, 5 and 6 (ES0392 Table 2); the package marking tells them apart.
  - name: "5"
    id_value: "0x2007"
    notes: Same REV_ID as revisions T, 4 and 6 (ES0392 Table 2); the package marking tells them apart.
  - name: "6"
    id_value: "0x2007"
    notes: Same REV_ID as revisions T, 4 and 5 (ES0392 Table 2); the package marking tells them apart.
source:
  document_id: ES0392
  document_revision: "16"
  date: 2026-10-30
  title: STM32H742xI/G, STM32H743xI/G, STM32H750xB, STM32H753xI device errata
  url: https://www.st.com/resource/en/errata_sheet/es0392-stm32h742xig-stm32h743xig-stm32h750xb-stm32h753xi-device-errata-stmicroelectronics.pdf
  section: Table 2
"""


def write(out):
    os.makedirs("data/st/stm32h7", exist_ok=True)
    with open("data/st/stm32h7/errata-es0392.yaml", "w") as f:
        f.write(HEAD)
        yaml.safe_dump(
            dict(schema_version="0.2", kind="errata", records=out),
            f,
            sort_keys=False,
            allow_unicode=True,
            width=100,
        )
    with open("data/st/stm32h7/revisions-stm32h743.yaml", "w") as f:
        f.write(REVMAP)


if __name__ == "__main__":
    out = build()
    ids = [r["id"] for r in out]
    assert len(out) == len(set(ids)) == len(STATUS) == 158, len(out)
    write(out)
    print(len(out))
