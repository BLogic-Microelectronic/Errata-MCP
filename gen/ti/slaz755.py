"""TI SLAZ755D (MSPM0L222x, MSPM0L122x and their -Q1 parts) advisories, read on
2026-12-13 through a web text extractor. Shared advisories were compared with
SLAZ741E, SLAZ742H, SLAZ758E and SLAZ763B text and reuse the summary whose
text matches. Writes data/ti/mspm0l222x/errata-slaz755.yaml."""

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
N763 = load("slaz763.py")["NEW"]

PARTS = ["MSPM0L222x", "MSPM0L122x"]
ALL = ["A", "B"]
UNV = ["affected_silicon_revisions"]
SRC = dict(
    document_id="SLAZ755",
    document_revision="D",
    date="2026-07-30",
    title="MSPM0L222x, MSPM0L122x, MSPM0L222x-Q1, MSPM0L122x-Q1 Microcontrollers Errata",
    url="https://www.ti.com/lit/pdf/SLAZ755",
)

FROM_741 = """ADC_ERR_05 COMP_ERR_03 CPU_ERR_01 CPU_ERR_02 CPU_ERR_03 CPU_ERR_04 CRC/CRCP_ERR_01
FLASH_ERR_05 FLASH_ERR_08 GPIO_ERR_03 GPIO_ERR_04 GPIO_ERR_06 I2C_ERR_03 I2C_ERR_05 I2C_ERR_06
I2C_ERR_07 I2C_ERR_08 I2C_ERR_09 I2C_ERR_10 I2C_ERR_13 I2C_ERR_15 SPI_ERR_03 SPI_ERR_04
SPI_ERR_05 SPI_ERR_06 SPI_ERR_07 SPI_ERR_10 SYSCTL_ERR_03 SYSCTL_ERR_05 SYSCTL_ERR_06
SYSOSC_ERR_01 SYSOSC_ERR_02 SYSOSC_ERR_04 SYSOSC_ERR_05 SYSOSC_ERR_06 TIMER_ERR_01 TIMER_ERR_04
TIMER_ERR_06 TIMER_ERR_07 UART_ERR_01 UART_ERR_02 UART_ERR_04 UART_ERR_05 UART_ERR_06
UART_ERR_07 UART_ERR_08 UART_ERR_09 UART_ERR_10 UART_ERR_11""".split()
# SLAZ741's FLASH_ERR_04 and I2C_ERR_04 are worded for that sheet; SLAZ742's match here.
FROM_742 = """ADC_ERR_06 FLASH_ERR_04 I2C_ERR_04 PMCU_ERR_08 PMCU_ERR_10 RST_ERR_02 SYSCTL_ERR_02
SYSCTL_ERR_04""".split()
FROM_758 = ["AES_ERR_01", "FLASH_ERR_09", "KEYSTORE_ERR_01", "PMCU_ERR_12", "SYSCTL_ERR_01"]
FROM_763 = ["RST_ERR_01"]

OVERRIDE = dict(N758["OVERRIDE"])
# SLAZ755 gives no workaround for SYSCTL_ERR_04.
OVERRIDE["SYSCTL_ERR_04"] = {
    3: "FLASHSEC survives a SYSRESET; only a write to SYSSTATUSCLR clears it.",
    5: None,
    6: "documentation_only",
}

NEW = {
 "COMP_ERR_04": ("comparator", "Comparator output toggles with the temperature sensor as input in standby",
  "The temperature sensor is off in standby, so a comparator that uses it as an input there toggles its output continuously.",
  ["Temperature sensor selected as comparator input", "Standby mode"],
  "Do not use the temperature sensor as a comparator input in standby.",
  "static", "functional", ["temperature-sensor", "standby"], {}),
 "LCD_ERR_01": ("lcd", "Low-power current takes longer to settle when the LCD module is off",
  "With the LCD module off, the device takes longer to reach the datasheet IDD in low-power modes.",
  ["LCD module off", "Low-power mode"],
  "In standby, turn the LCD module on to reach the specified IDD sooner; there is no workaround in shutdown.",
  "documentation_only", "performance", ["power-consumption", "low-power"], {"unverified": UNV}),
 "LFSS_ERR_01": ("power", "VBAT current rises when VDD is below VBAT",
  "Extra current flows from VBAT when VBAT is higher than VDD.",
  ["VBAT higher than VDD"],
  "Keep VDD above VBAT to keep the VBAT current low.",
  "documentation_only", "performance", ["vbat", "power-consumption"], {"unverified": UNV}),
 "LFSS_ERR_02": ("power", "VBAT current rises with LFXT and IWDT running together",
  "VBAT current increases markedly when the IWDT is enabled while LFXT is the VBAT-domain clock source.",
  ["IWDT enabled", "LFXT as VBAT clock source"],
  "Do not run the IWDT and LFXT at the same time.",
  "static", "performance", ["vbat", "iwdt", "lfxt", "power-consumption"], {"unverified": UNV}),
 "LFSS_ERR_03": ("system", "LFSS interrupt flags reach RIS only when the IMASK bit is set",
  "For all LFSS interrupts, the RIS flag is set only when the matching IMASK bit in EVENT0 or EVENT1 is enabled, so status cannot be polled with the interrupt masked.",
  ["Software polls LFSS RIS with the interrupt masked"],
  "Set the matching IMASK bit in EVENT0 or EVENT1 so RIS and MIS update, and leave the interrupt disabled in the NVIC if only polling is wanted.",
  "static", "functional", ["lfss", "interrupt"], {}),
 "LFXT_ERR_01": ("clock", "LFXT clock does not run until LFCLKCFG is written",
  "After STARTLFXT, CLKSTATUS updates but the LFXT clock does not reach LFCLK until LFCLKCFG is written; after a VBAT power cycle with LFXT feeding LFCLK, LFCLK stays silent until that write.",
  ["LFXT started from its reset state", "VBAT power cycle with LFXT as LFCLK source"],
  "Write LFCLKCFG (for example the XT1DRIVE field) each time LFXT starts from its reset state.",
  "static", "functional", ["lfxt", "lfclk"], {}),
 "LFXT_ERR_02": ("clock", "LFCLKMUX reports LFOSC after a VDD power cycle while LFXT still runs",
  "After a VDD-domain power cycle, the LFCLKMUX status shows LFOSC although LFCLK still comes from LFXT.",
  ["LFXT as LFCLK source", "VDD-domain power cycle"],
  "Ignore LFCLKMUX after a VDD power cycle, or configure LFXT again.",
  "static", "cosmetic", ["lfxt", "status"], {}),
 "PMCU_ERR_09": ("power", "RSTCAUSE reads 0xC after a POR from NRST held over 1 s",
  "After a POR caused by holding NRST low for more than 1 s, RSTCAUSE reads 0xC instead of 0x2.",
  ["POR from NRST held low for more than 1 s"],
  "Write a non-zero value to a SHUTDNSTOREx byte after reading RSTCAUSE; on the next 0xC, cleared data means a POR and kept data a BOR.",
  "static", "functional", ["reset-cause", "nrst"], {}),
 "RTC_A_ERR_02": ("rtc", "RTC timestamp registers are not cleared by an LFSS software POR",
  "After an LFSSRST software POR, the RTC timestamp (TS) data registers keep their values instead of resetting to 0.",
  ["LFSSRST software POR", "RTC timestamp registers read afterwards"],
  "Clear the timestamp registers through TSCLR.",
  "static", "functional", ["timestamp", "lfssrst"], {}),
 "SRAM_ERR_01": ("ram", "Mixing ECC and non-ECC SRAM apertures between CPU and DMA can fault",
  "If the CPU uses the No-ECC/Parity SRAM aperture while DMA uses the ECC aperture, intermittent faults can occur.",
  ["CPU and DMA access SRAM through different apertures"],
  "Use the same aperture type for CPU and DMA, and avoid concurrent DMA while injecting faults for safety diagnostics.",
  "static", "functional", ["ecc", "dma"], {}),
 "TAMPERIO_ERR_01": ("gpio", "LFSS I/O latched in IOMUX mode loses its state on a VDD power cycle",
  "An LFSS I/O latched in IOMUX mode keeps its state through Shutdown but loses it when VDD is power-cycled.",
  ["LFSS I/O latched in IOMUX mode", "VDD power cycle"],
  "Configure the LFSS I/O in tamper mode to keep its state across a VDD power cycle.",
  "static", "functional", ["tamper", "vbat"], {}),
 "UART_ERR_03": ("usart", "False RX interrupts with 3x oversampling from MFCLK or BUSCLK",
  "With the UART clocked from BUSCLK or MFCLK and 3x oversampling, RXINT can be set erroneously and transmitted data can be corrupted.",
  ["3x oversampling", "UART clocked from BUSCLK or MFCLK"],
  "Use a higher oversampling rate with BUSCLK or MFCLK, or clock the UART from LFCLK when 3x is needed.",
  "static", "data_corruption", ["oversampling"], {}),
}
# One mark in the table whose column the text extract does not show.
EXTRA = {"ADC_ERR_06": {"unverified": UNV}}


def main():
    rows = []
    for advs, base in ((FROM_741, B741), (FROM_742, B742)):
        for adv in advs:
            row = list(base[adv])
            for i, v in OVERRIDE.get(adv, {}).items():
                row[i] = v
            row[9] = EXTRA.get(adv, {})
            rows.append(tuple(row))
    rows += [(a,) + tuple(N758["NEW"][a][:8]) + ({},) for a in FROM_758]
    rows += [(a,) + tuple(N763[a][:8]) + ({},) for a in FROM_763]
    rows += [(a,) + row for a, row in NEW.items()]
    rows.sort(key=lambda r: (r[0].split("_ERR_")[0], r[0]))
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows:
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0l222x-{per}-{slug}", vendor_ref=adv, vendor="ti",
                   family="mspm0l222x", part_numbers=PARTS,
                   affected_silicon_revisions=ALL, fixed_in_revision=None,
                   peripheral=per, title=title, description_summary=summ,
                   trigger_conditions=trig, impact=imp)
        w = {"status": "available" if wa else "none"}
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
    assert len(out) == len({r["id"] for r in out}) == 75, len(out)
    head = """# MSPM0L222x and MSPM0L122x errata from TI SLAZ755D (2026-07-30).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# SLAZ755 also covers MSPM0L222x-Q1 and MSPM0L122x-Q1; those part numbers start
# with the same characters, so the patterns below match them too.
# Affected revisions come from the functional advisory table (columns Rev A and
# Rev B). ADC_ERR_06, LCD_ERR_01, LFSS_ERR_01 and LFSS_ERR_02 have one mark
# whose column the extracted text does not show; they are recorded for A and B
# with revisions unverified. I2C_ERR_01 is listed without marks and the sheet
# says it does not affect this device, so it has no record. GPIO_ERR_03 is a
# debug-only advisory listed for A and B.
"""
    path = pathlib.Path("data/ti/mspm0l222x/errata-slaz755.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


main()
