"""TI SLAZ771A (MSPM0G321x, MSPM0G320x, MSPM0G121x, MSPM0G120x and the -Q1
parts) advisories, read on 2026-12-13 through a web text extractor. Shared
advisories were compared with SLAZ741E, SLAZ742H, SLAZ758E, SLAZ759B, SLAZ763B
and SLAZ766A text and reuse the summary whose text matches. Writes
data/ti/mspm0g321x/errata-slaz771.yaml."""

import pathlib
import yaml

HERE = pathlib.Path(__file__).parent


def load(name):
    ns = {"__file__": str(HERE / name)}
    exec((HERE / name).read_text().split("\ndef main")[0], ns)
    return ns


B741 = {r[0]: r for r in load("slaz741.py")["R"]}
B742 = {r[0]: r for r in load("slaz742.py")["R"]}
N758 = load("slaz758.py")
N759 = load("slaz759.py")["NEW"]
N763 = load("slaz763.py")["NEW"]
N766 = load("slaz766.py")["NEW"]

PARTS = ["MSPM0G321x", "MSPM0G320x", "MSPM0G121x", "MSPM0G120x"]
ALL = ["A", "B"]
UNV = ["affected_silicon_revisions"]
SRC = dict(
    document_id="SLAZ771",
    document_revision="A",
    date="2026-10-05",
    title=("MSPM0G321x, MSPM0G320x, MSPM0G321x-Q1, MSPM0G320x-Q1, MSPM0G121x, "
           "MSPM0G120x Mixed-Signal Microcontrollers Errata"),
    url="https://www.ti.com/lit/pdf/SLAZ771",
)

FROM_742 = """BSL_ERR_01 CPU_ERR_02 FCC_ERR_01 FLASH_ERR_04 FLASH_ERR_05 FLASH_ERR_08
MATHACL_ERR_01 RST_ERR_01 SPI_ERR_10 SYSCTL_ERR_02 SYSCTL_ERR_03 SYSCTL_ERR_04 SYSCTL_ERR_05
SYSCTL_ERR_06 SYSOSC_ERR_01 SYSOSC_ERR_02 SYSOSC_ERR_06 SYSPLL_ERR_01 TIMER_ERR_04
TIMER_ERR_06 TIMER_ERR_07""".split()
FROM_741 = ["CPU_ERR_03", "FLASH_ERR_03", "SYSOSC_ERR_04", "SYSOSC_ERR_05"]
FROM_758 = ["AES_ERR_01", "KEYSTORE_ERR_01", "SYSCTL_ERR_01"]
FROM_759 = ["GPIO_ERR_05", "GPIO_ERR_06"]
FROM_763 = ["PMCU_ERR_13"]
FROM_766 = """COMP_ERR_06 SYSCTL_ERR_11 SYSCTL_ERR_12 UNICOMMI2CC_ERR_01 UNICOMMI2CC_ERR_02
UNICOMMI2CC_ERR_03 UNICOMMSPI_ERR_02 UNICOMMSPI_ERR_03 UNICOMMSPI_ERR_04 UNICOMMUART_ERR_06
UNICOMMUART_ERR_07 UNICOMMUART_ERR_09 UNICOMMUART_ERR_10""".split()

# Row index: 2 title, 3 summary, 4 triggers, 5 workaround, 6 detectability.
OVERRIDE = {
    "SYSPLL_ERR_01": N758["OVERRIDE"]["SYSPLL_ERR_01"],
    "UNICOMMI2CC_ERR_01": {
        2: "Controller BUSY status sets 2 to 3 functional clocks after a transfer starts",
        3: "After BUSRUN or FRAME_START starts a controller transfer, BUSY asserts only about 2 to 3 I2C functional clock cycles later, so polling it at once can read it clear; slow functional clocks make this more likely.",
    },
    "UNICOMMUART_ERR_06": {
        2: "RX and line timeouts fire half a bit early because idle starts mid stop bit",
        3: "The receiver moves from the stop bit to idle in the middle of the stop bit, so the RTOUT and LTOUT counters start half a baud period early and their events come too soon.",
    },
    "UNICOMMUART_ERR_10": {
        2: "LIN counter registers ignore writes unless CLKDIV is 0",
        3: "With CLKDIV set to anything other than 0, writes to LINC0 and LINC1 have no effect.",
        4: ["UNICOMM UART with LIN", "CLKDIV other than 0", "LINC0 or LINC1 written"],
        5: "Set CLKDIV to 0, write LINC0/LINC1, then restore CLKDIV.",
    },
}

NEW = {
 "RST_ERR_03": ("reset", "Reset cause is not updated after an NRST pulse following an LFCLK monitor failure",
  "After an LFCLK monitor failure, an NRST pulse shorter than 1 s resets the device correctly but RESETCAUSE keeps its previous value of 0.",
  ["LFCLK monitor failure", "NRST pulse shorter than 1 s"],
  None, "documentation_only", "functional", ["reset-cause", "lfclk-monitor", "nrst"], {}),
 "UNICOMMUART_ERR_12": ("usart", "Clearing TXE mid-frame holds TX low and BUSY set",
  "If CTL0.TXE is cleared during a transmission, the frame does not finish, TX is held low and BUSY stays 1 until TXE is set again.",
  ["UNICOMM UART transmitting", "CTL0.TXE cleared mid-frame"],
  "Wait for BUSY to go low before clearing CTL0.TXE.",
  "static", "functional", ["unicomm", "busy-flag", "transmit-enable"], {}),
 "UNICOMMUART_ERR_13": ("usart", "RX timeout interrupt comes one functional clock early",
  "The RTOUT interrupt fires one functional clock cycle before the configured time.",
  ["UNICOMM UART", "RX timeout used"],
  "Allow for RTOUT arriving one functional clock early.",
  "documentation_only", "functional", ["unicomm", "timeout"], {}),
 "UNICOMMUART_ERR_14": ("usart", "CTS interrupt fires on both edges of CTS",
  "The CTS interrupt is raised on the rising edge of the CTS line as well as on the falling edge, where only the falling edge is intended.",
  ["UNICOMM UART with CTS flow control", "CTS interrupt used"],
  "Watch STAT.CTS going to 1, which marks the falling edge, instead of the raw interrupt bit.",
  "static", "functional", ["unicomm", "cts", "flow-control", "interrupt"], {}),
 "UNICOMMUART_ERR_15": ("usart", "A SENDIDLE toggle within one functional clock is missed",
  "LCRH.SENDIDLE is sampled on the functional clock, so toggling it and restoring it between two clock edges is missed and no IDLELINE frame is sent.",
  ["UNICOMM UART in IDLELINE mode", "LCRH.SENDIDLE toggled and restored within one functional clock"],
  "Keep LCRH.SENDIDLE at its new value for more than one functional clock period before changing it back.",
  "static", "functional", ["unicomm", "idle-line"], {}),
 "VREF_ERR_05": ("vrefbuf", "VREF READY0 stays low while the comparator is in sampled mode",
  "With the comparator in sampled (ultra-low-power) mode, REFMODE = 1, the VREF READY0 status for VREF0 stays low.",
  ["Comparator in sampled mode (REFMODE = 1)", "VREF READY0 polled"],
  "Poll READY0 before enabling the comparator, or with the comparator in static mode, not in sampled mode.",
  "static", "functional", ["comparator", "ready-flag"], {}),
}

# The errata notes say these no longer affect the device, and the table has one
# mark for each whose column the text extract does not show: recorded for
# revision A only, with revisions unverified.
SINGLE = """GPIO_ERR_05 GPIO_ERR_06 PMCU_ERR_13 RST_ERR_01 SYSCTL_ERR_01 SYSCTL_ERR_05
SYSCTL_ERR_06 SYSPLL_ERR_01 VREF_ERR_05""".split()
# The notes say these no longer affect the device, but the table marks both
# revisions: recorded for A and B, with revisions unverified.
CONFLICT = ["SYSOSC_ERR_01", "SYSOSC_ERR_04"]


def rows():
    out = []
    for advs, base in ((FROM_742, B742), (FROM_741, B741)):
        for adv in advs:
            out.append(tuple(base[adv][:9]) + ({},))
    for names, src in ((FROM_758, N758["NEW"]), (FROM_759, N759), (FROM_763, N763)):
        out += [(a,) + tuple(src[a][:8]) + ({},) for a in names]
    out += [(a,) + tuple(N766[a]) for a in FROM_766]
    out += [(a,) + row for a, row in NEW.items()]
    fixed = []
    for r in out:
        r = list(r)
        for i, v in OVERRIDE.get(r[0], {}).items():
            r[i] = v
        ex = dict(r[9])
        if r[0] in SINGLE:
            ex.update(revs=["A"], unverified=UNV)
        elif r[0] in CONFLICT:
            ex.update(unverified=UNV)
        r[9] = ex
        fixed.append(tuple(r))
    fixed.sort(key=lambda r: (r[0].split("_ERR_")[0], r[0]))
    return fixed


def main():
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows():
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0g321x-{per}-{slug}", vendor_ref=adv, vendor="ti",
                   family="mspm0g321x", part_numbers=PARTS,
                   affected_silicon_revisions=ex.get("revs", ALL), fixed_in_revision=None,
                   peripheral=per, title=title, description_summary=summ,
                   trigger_conditions=trig, impact=imp)
        w = {"status": ex.get("wa_status", "available") if wa else "none"}
        if wa:
            w["summary"] = wa
        rec["workaround"] = w
        rec["detectability"] = det
        rec["source"] = dict(SRC, section=adv)
        if tags:
            rec["tags"] = tags
        if ex.get("unverified"):
            rec["unverified_fields"] = ex["unverified"]
        out.append(rec)
    assert len(out) == len({r["id"] for r in out}) == 50, len(out)
    head = """# MSPM0G321x, MSPM0G320x, MSPM0G121x and MSPM0G120x errata (and the -Q1
# parts) from TI SLAZ771A (2026-10-05).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# The literature number on every page is SLAZ771A; the revision history line
# reads "Changes from May 31, 2026 to October 5, 2026 (from Revision A (May
# 2026) to Revision B (October 2026))". We cite the literature number, as TI's
# site does, and the date at the end of that range.
# The functional table has columns Rev A and Rev B. The errata notes say nine
# advisories no longer affect the device; each has one mark whose column the
# text extract does not show, so they are recorded for revision A with
# revisions unverified. The notes also say SYSOSC_ERR_01 and SYSOSC_ERR_04 no
# longer affect the device while the table marks both revisions; those are
# recorded for A and B with revisions unverified.
"""
    path = pathlib.Path("data/ti/mspm0g321x/errata-slaz771.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


if __name__ == "__main__":
    main()
