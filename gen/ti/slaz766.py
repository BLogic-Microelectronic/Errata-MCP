"""TI SLAZ766A (MSPM0L112x and MSPM0L211x) advisories, read on 2026-12-13
through a web text extractor. Shared advisories were compared with SLAZ741E,
SLAZ742H, SLAZ755D, SLAZ758E, SLAZ759B and SLAZ763B text and reuse the summary
whose text matches. Writes data/ti/mspm0l211x/errata-slaz766.yaml."""

import pathlib
import yaml

HERE = pathlib.Path(__file__).parent


def load(name):
    ns = {"__file__": str(HERE / name)}
    exec((HERE / name).read_text().split("\ndef main")[0], ns)
    return ns


B741 = {r[0]: r for r in load("slaz741.py")["R"]}
B742 = {r[0]: r for r in load("slaz742.py")["R"]}
N755 = load("slaz755.py")
N758 = load("slaz758.py")["NEW"]
N759 = load("slaz759.py")["NEW"]
N763 = load("slaz763.py")["NEW"]

PARTS = ["MSPM0L112x", "MSPM0L211x"]
ALL = ["A"]
SRC = dict(
    document_id="SLAZ766",
    document_revision="A",
    date="2026-08-18",
    title="MSPM0L112x and MSPM0L211x Microcontroller Errata",
    url="https://www.ti.com/lit/pdf/SLAZ766",
)

FROM_742 = """CPU_ERR_02 CPU_ERR_03 FCC_ERR_01 FLASH_ERR_04 FLASH_ERR_05 FLASH_ERR_08
RST_ERR_02 SYSCTL_ERR_02 SYSCTL_ERR_03 SYSCTL_ERR_05 SYSCTL_ERR_06 SYSOSC_ERR_01
SYSOSC_ERR_02 TIMER_ERR_04 TIMER_ERR_06 TIMER_ERR_07""".split()
FROM_741 = ["FLASH_ERR_03", "SYSOSC_ERR_04", "SYSOSC_ERR_05"]
FROM_742_OVR = {"SYSCTL_ERR_04": N755["OVERRIDE"]["SYSCTL_ERR_04"]}
FROM_758 = ["AES_ERR_01", "KEYSTORE_ERR_01", "SYSCTL_ERR_01"]
FROM_759 = ["PMCU_ERR_14"]
FROM_763 = ["RST_ERR_01"]

NEW = {
 "COMP_ERR_06": ("comparator", "Comparator output-ready flag is delayed when SYSOSC is off",
  "OUTRDYIFG, which gates all comparator interrupts after the comparator is enabled or its inputs change, needs SYSOSC at 4 MHz or more; with SYSOSC disabled it sets about 2 LFCLK cycles (about 60 us) late.",
  ["Comparator enabled or IPSEL/IMSEL changed", "SYSOSC disabled by a low-power mode, or the clock moved to LFCLK"],
  "Enable and configure the comparator, wait for the OUTRDYIFG interrupt, and only then enter a low-power mode that turns SYSOSC off or switch to LFCLK.",
  "static", "functional", ["outrdyifg", "low-power"], {}),
 "SYSCTL_ERR_11": ("power", "Unexpected BOR and NMI with FCL on in RUN2 or SLEEP2",
  "With the frequency correction loop enabled and the device in RUN2 or SLEEP2, an unexpected brown-out event is reported, followed by an NMI, when the BOR1, BOR2 or BOR3 monitor is used.",
  ["BOR1, BOR2 or BOR3 monitor in use", "FCL enabled", "RUN2 or SLEEP2"],
  "When the BOR1/2/3 monitor is used, do not enable FCL together with RUN2 or SLEEP2.",
  "static", "hang_or_reset", ["bor", "fcl", "nmi"], {}),
 "SYSCTL_ERR_12": ("power", "BOR mask is not cleared with FCL on in RUN2 or SLEEP2",
  "With FCL enabled in RUN2 or SLEEP2, the BOR mask logic stays set after the first brown-out event until software enables SYSOSC again, so later BOR events are not detected.",
  ["BOR1, BOR2 or BOR3 detection needed", "FCL enabled", "RUN2 or SLEEP2"],
  "Avoid FCL with RUN2 or SLEEP2 when BOR detection is needed, clear the BOR mask flag in the BOR or NMI handler after the masking period, or toggle the SYSOSC enable periodically to clear the mask.",
  "static", "functional", ["bor", "fcl"], {}),
 "UNICOMMI2CC_ERR_01": ("i2c", "Controller BUSY status sets about 2 functional clocks after a transfer starts",
  "After BUSRUN or FRAME_START starts a controller transfer, BUSY asserts only about 2 I2C functional clock cycles later, so polling it at once can read it clear; slow functional clocks and high compiler optimisation make this more likely.",
  ["UNICOMM I2C controller", "BUSY polled right after starting a transfer"],
  "Wait 3 I2C functional clock cycles before polling BUSY (3 x clock divider x CPU clock / functional clock source frequency, in CPU cycles).",
  "static", "functional", ["unicomm", "busy-flag"], {}),
 "UNICOMMI2CC_ERR_02": ("i2c", "Extra RXDONE interrupt at stop after a manual ACK with ACK control enabled",
  "With ACK control enabled, writing CTR.ACK in the RXDONE handler before the stop condition puts the right ACK or NACK on the bus but raises an extra RXDONE interrupt at the following stop.",
  ["UNICOMM I2C controller", "ACK control enabled", "CTR.ACK written before the stop condition"],
  "Disable the RXDONE interrupt before writing CTR.ACK and enable it again before the next transfer.",
  "static", "functional", ["unicomm", "ack-control", "interrupt"], {}),
 "UNICOMMI2CC_ERR_03": ("i2c", "SCL runs below the set speed with clock stretching enabled",
  "With clock stretching enabled (CR.CLKSTRETCH = 1), SCL runs slower than configured, for example about 360 to 390 kHz for a 400 kHz setting; 100 kHz and 1 MHz are affected the same way.",
  ["UNICOMM I2C controller", "Clock stretching enabled"],
  "Disabling clock stretching gives the configured SCL speed, but the sheet does not recommend it and says the lower speed has little effect on communication.",
  "documentation_only", "performance", ["unicomm", "clock-stretching", "scl-frequency"], {"wa_status": "partial"}),
 "UNICOMMSPI_ERR_02": ("spi", "SPI BUSY does not reflect TX FIFO contents",
  "BUSY does not depend on the TX FIFO, so after the FIFO is loaded it may stay low until the transfer starts, mainly with a slow clock such as LFCLK or a clock divider above 1.",
  ["UNICOMM SPI", "Slow CLKSEL source or CLKDIV greater than 1", "BUSY read after loading the TX FIFO"],
  "Check the TX FIFO empty status bit instead of BUSY.",
  "static", "functional", ["unicomm", "busy-flag", "fifo"], {}),
 "UNICOMMSPI_ERR_03": ("spi", "RX timeout flag is not set on a repeated transfer after CPU reads",
  "With the RX timeout enabled, RTOUT sets after the first transfer, but if the CPU then reads the RX FIFO and clears the interrupt through IIDX without resetting or disabling the module, RTOUT does not set on a second identical transfer.",
  ["UNICOMM SPI", "RX timeout enabled", "RX FIFO read by the CPU and interrupt cleared through IIDX"],
  "Read the RX FIFO with DMA, or reset the UNICOMM SPI module after the CPU reads the RX FIFO.",
  "static", "functional", ["unicomm", "timeout", "fifo"], {}),
 "UNICOMMSPI_ERR_04": ("spi", "Old data appears on the first clock after a data size mismatch and RXCLR",
  "If controller and peripheral use different data sizes (DSS), exchange data and then clear the FIFO with RXCLR, a later transfer with matching sizes still shifts in old data on the first SCLK edge.",
  ["UNICOMM SPI", "Controller and peripheral DSS differ", "FIFO cleared with RXCLR"],
  "Use the same DSS setting on the controller and the peripheral.",
  "static", "data_corruption", ["unicomm", "data-size", "fifo"], {}),
 "UNICOMMUART_ERR_01": ("usart", "IrDA receive has no glitch filter",
  "In IrDA mode there is no glitch filter, so glitches on the data line are taken as valid pulses, putting unexpected data in the FIFO and upsetting the LTOUT computation.",
  ["UNICOMM UART in IrDA mode", "Glitches on the receive line"],
  None, "documentation_only", "data_corruption", ["unicomm", "irda", "glitch"], {}),
 "UNICOMMUART_ERR_02": ("usart", "A glitch in the idle period can drop the next address byte in IDLELINE mode",
  "In IDLELINE mode, a glitch at a particular point of the idle period can corrupt idle detection so the receiver drops the following address byte; not every glitch does this.",
  ["UNICOMM UART in IDLELINE multiprocessor mode", "Glitch during the idle period"],
  None, "documentation_only", "data_corruption", ["unicomm", "idle-line", "glitch"], {}),
 "UNICOMMUART_ERR_03": ("usart", "Glitches corrupt received data in Manchester mode",
  "Glitches in a Manchester-encoded stream disturb the edge timing and give wrong received data.",
  ["UNICOMM UART in Manchester mode", "Glitches on the receive line"],
  None, "documentation_only", "data_corruption", ["unicomm", "manchester", "glitch"], {}),
 "UNICOMMUART_ERR_04": ("usart", "Glitches in the LIN break or sync field lose the frame",
  "In LIN mode, a glitch during the break field resets the counter and breaks break detection, and a glitch during the sync field raises false LINC0/LINC1 interrupts and fails sync validation; either way data is lost.",
  ["UNICOMM UART in LIN mode", "Glitch during the break or sync field"],
  None, "documentation_only", "data_corruption", ["unicomm", "lin", "glitch"], {}),
 "UNICOMMUART_ERR_05": ("usart", "A glitch on an idle line shifts the LTOUT event",
  "In normal UART mode, a glitch while the line is idle moves the LTOUT event by 1 to 2 baud clocks.",
  ["UNICOMM UART", "Glitch while the line is idle"],
  None, "documentation_only", "functional", ["unicomm", "timeout", "glitch"], {}),
 "UNICOMMUART_ERR_06": ("usart", "RX timeout fires early because idle starts mid stop bit",
  "The receiver moves from the stop bit to idle in the middle of the stop bit, so the RTOUT counter starts early and the RTOUT interrupt comes before it should.",
  ["UNICOMM UART", "RX timeout used"],
  "Add half a stop bit period to the RTOUT count.",
  "static", "functional", ["unicomm", "timeout", "stop-bit"], {}),
 "UNICOMMUART_ERR_07": ("usart", "RTS stays low after the UART is disabled in RS-232 mode",
  "When the UART is disabled, RTS stays low instead of returning to its idle high level.",
  ["UNICOMM UART with RTS flow control", "UART disabled"],
  "In software, enable the internal pull-up and put the RTS pin in Hi-Z.",
  "static", "functional", ["unicomm", "rts", "flow-control"], {}),
 "UNICOMMUART_ERR_09": ("usart", "ISO-7816 at 9600 baud needs a UART clock above 57 MHz",
  "Smartcard mode uses 372 clocks per bit with a fixed 16x oversampling, so 9600 baud needs a UART clock of at least about 57.1 MHz.",
  ["UNICOMM UART in ISO-7816 smartcard mode", "9600 baud", "UART clock below about 57.1 MHz"],
  None, "documentation_only", "functional", ["unicomm", "smartcard", "baud-rate"], {}),
 "UNICOMMUART_ERR_10": ("usart", "LIN register settings are kept only with CLKDIV set to 1",
  "In the UART-with-LIN variant, LIN register settings are discarded unless CLKDIV is 1.",
  ["UNICOMM UART with LIN", "CLKDIV other than 1"],
  None, "static", "functional", ["unicomm", "lin", "clock-divider"], {}),
}


def rows():
    out = []
    for adv in FROM_742:
        out.append(tuple(B742[adv][:9]) + ({},))
    for adv, ovr in FROM_742_OVR.items():
        row = list(B742[adv])
        for i, v in ovr.items():
            row[i] = v
        out.append(tuple(row[:9]) + ({},))
    for adv in FROM_741:
        out.append(tuple(B741[adv][:9]) + ({},))
    for names, src in ((FROM_758, N758), (FROM_759, N759), (FROM_763, N763)):
        out += [(a,) + tuple(src[a][:8]) + ({},) for a in names]
    out += [(a,) + row for a, row in NEW.items()]
    out.sort(key=lambda r: (r[0].split("_ERR_")[0], r[0]))
    return out


def main():
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows():
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0l211x-{per}-{slug}", vendor_ref=adv, vendor="ti",
                   family="mspm0l211x", part_numbers=PARTS,
                   affected_silicon_revisions=ALL, fixed_in_revision=None,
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
        out.append(rec)
    assert len(out) == len({r["id"] for r in out}) == 43, len(out)
    head = """# MSPM0L112x and MSPM0L211x errata from TI SLAZ766A (2026-08-18).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# The literature number on every page is SLAZ766A; the revision history line
# calls the same change "Revision A (Nov 2025) to Revision B (Aug 2026)" and
# dates it August 18, 2026. We cite the literature number, as TI's site does.
# The functional advisory table has one column, "Rev A", and marks all 43
# advisories. UNICOMMUART_ERR_08 and UNICOMMUART_ERR_11 are described in the
# sheet but are not in that table, so they have no record here.
"""
    path = pathlib.Path("data/ti/mspm0l211x/errata-slaz766.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


if __name__ == "__main__":
    main()
