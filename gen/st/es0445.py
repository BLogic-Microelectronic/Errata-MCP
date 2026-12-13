"""ES0445 (STM32H745xI/G, STM32H755xI, STM32H747xI/G, STM32H757xI) records from
ES0445 Rev 7 (2026-10-30), read section by section from the PDF on 2026-12-13.

Most ES0445 sections have the same text as an ES0392 section; those reuse the
ES0392 summary (MAP, ES0445 section -> ES0392 section). Sections with no twin
are in es0445_r.py. Writes the data files."""

import os

import yaml

exec(open("gen/st/es0392_r.py").read())  # defines R (ES0392)
exec(open("gen/st/es0445_r.py").read())  # defines N (ES0445 only)

REVS = ["U", "V", "T", "4", "5", "6"]  # Table 2 order
PARTS = [
    "STM32H745xI",
    "STM32H745xG",
    "STM32H755xI",
    "STM32H747xI",
    "STM32H747xG",
    "STM32H757xI",
]
DATE = "2026-10-30"  # revision history, revision 7
SRC = dict(
    document_id="ES0445",
    document_revision="7",
    title="STM32H745xI/G, STM32H755xI, STM32H747xI/G, STM32H757xI device errata",
    url="https://www.st.com/resource/en/errata_sheet/es0445-stm32h745xig-stm32h755xi-stm32h747xig-stm32h757xi-device-errata-stmicroelectronics.pdf",
)
ST = {"A": "available", "P": "partial", "N": "none"}
PREFIX = "st-stm32h7-745"
STATUS = {}
for line in open("gen/st/es0445_table3.txt"):
    if line.strip():
        sec, st = line.split()[:2]
        STATUS[sec] = st
MAP = {}
for line in open("gen/st/es0445_map.txt"):
    if line.strip() and not line.startswith("#"):
        a, b = line.split()
        MAP[a] = b
# Section whose text names revisions that ES0445 does not list.
REV_UNVERIFIED = {"2.3.5"}


def build():
    old = {t[0]: t for t in R}
    rows = [t for t in N]
    own = {t[0] for t in N}
    for sec, src in MAP.items():
        if sec not in own:
            t = old[src]
            # ES0392 summaries that cite its own revision for an empty description.
            rows.append((sec,) + t[1:4] + (t[4].replace("in Rev 16", "in Rev 7"),) + t[5:])
    out = []
    for sec, per, slug, title, summ, trig, wa, det, imp, tags in rows:
        st = STATUS[sec]
        assert len(st) == 1, sec
        rec = dict(
            id=f"{PREFIX}-{slug}",
            vendor="st",
            family="stm32h7",
            part_numbers=PARTS,
            affected_silicon_revisions=REVS,
            fixed_in_revision=None,
            peripheral=per,
            title=title,
            description_summary=summ,
            trigger_conditions=trig,
        )
        if imp:
            rec["impact"] = imp
        w = dict(status=ST[st])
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


HEAD = """# STM32H745xI/G, STM32H755xI, STM32H747xI/G and STM32H757xI errata from ST
# ES0445 Rev 7 (2026-10-30).
# Summaries are our own words; read the cited section before relying on them.
# Table 3 has one column, "T, U, V, 4, 5, 6", so every record lists all six
# revisions. Its marks give the workaround status.
# Most sections have the same text as an ES0392 section (STM32H743 and related
# lines); those records reuse our ES0392 summary, with the ES0445 section number.
# Section 2.3.5 names silicon revisions Y, W, V and X, which ES0445 does not
# list; its revision list follows Table 3 and is marked unverified.
# Sections 2.2.4 and 2.2.5 repeat sections 2.2.1 and 2.2.2 in ES0445 itself;
# each has its own record. Sections 2.13.1 and 2.25.12 have an empty description
# in Rev 7; their summaries come from the title and workaround.
# Documentation errata (Table 4) have no record.
"""

REVMAP = """# Silicon revisions of STM32H745xI/G, STM32H755xI, STM32H747xI/G and STM32H757xI,
# from ES0445 Rev 7, Table 2 ("Device variants"), which gives all four lines one
# set of revisions.
#
# Table 2 gives one REV_ID to several markings: U and V read 0x2003, and T, 4, 5
# and 6 read 0x2007. A REV_ID read from the chip cannot tell these revisions
# apart; the package marking can (Table 2, note 1). The DEV_ID of this group is
# not set here: no ST document read for this file states it.
schema_version: "0.2"
kind: revision_map
vendor: st
family: stm32h7
part_numbers: [STM32H745xI, STM32H745xG, STM32H755xI, STM32H747xI, STM32H747xG, STM32H757xI]
id_source:
  location: DBGMCU_IDCODE
  field: REV_ID
  notes: REV_ID is bits 15:0 of DBGMCU_IDCODE (ES0445 Table 2, note 2).
revisions:
  - name: U
    id_value: "0x2003"
    notes: Same REV_ID as revision V (ES0445 Table 2); the package marking tells them apart.
  - name: V
    id_value: "0x2003"
    notes: Same REV_ID as revision U (ES0445 Table 2); the package marking tells them apart.
  - name: T
    id_value: "0x2007"
    notes: Same REV_ID as revisions 4, 5 and 6 (ES0445 Table 2); the package marking tells them apart.
  - name: "4"
    id_value: "0x2007"
    notes: Same REV_ID as revisions T, 5 and 6 (ES0445 Table 2); the package marking tells them apart.
  - name: "5"
    id_value: "0x2007"
    notes: Same REV_ID as revisions T, 4 and 6 (ES0445 Table 2); the package marking tells them apart.
  - name: "6"
    id_value: "0x2007"
    notes: Same REV_ID as revisions T, 4 and 5 (ES0445 Table 2); the package marking tells them apart.
source:
  document_id: ES0445
  document_revision: "7"
  date: 2026-10-30
  title: STM32H745xI/G, STM32H755xI, STM32H747xI/G, STM32H757xI device errata
  url: https://www.st.com/resource/en/errata_sheet/es0445-stm32h745xig-stm32h755xi-stm32h747xig-stm32h757xi-device-errata-stmicroelectronics.pdf
  section: Table 2
"""


def write(out):
    os.makedirs("data/st/stm32h7", exist_ok=True)
    with open("data/st/stm32h7/errata-es0445.yaml", "w") as f:
        f.write(HEAD)
        yaml.safe_dump(
            dict(schema_version="0.2", kind="errata", records=out),
            f,
            sort_keys=False,
            allow_unicode=True,
            width=100,
        )
    with open("data/st/stm32h7/revisions-stm32h745.yaml", "w") as f:
        f.write(REVMAP)


if __name__ == "__main__":
    out = build()
    ids = [r["id"] for r in out]
    assert len(out) == len(set(ids)) == len(STATUS) == 116, len(out)
    write(out)
    print(len(out))
