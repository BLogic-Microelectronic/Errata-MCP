"""TI SLAZ759B (MSPM0L111x) advisories, read on 2026-12-13 through a web text
extractor. Shared advisories were compared with SLAZ741E, SLAZ742H, SLAZ753D
and SLAZ758E text and reuse the summary whose text matches. Writes
data/ti/mspm0l111x/errata-slaz759.yaml."""

import pathlib
import yaml

HERE = pathlib.Path(__file__).parent


def load(name):
    ns = {"__file__": str(HERE / name)}
    exec((HERE / name).read_text().split("\ndef main")[0], ns)
    return ns


B741 = {r[0]: r for r in load("slaz741.py")["R"]}
B742 = {r[0]: r for r in load("slaz742.py")["R"]}
N753 = load("slaz753.py")["NEW"]
N758 = load("slaz758.py")

PARTS = ["MSPM0L111x"]
ALL = ["A", "B"]
SRC = dict(
    document_id="SLAZ759",
    document_revision="B",
    date="2026-07-31",
    title="MSPM0L111x Microcontrollers Errata",
    url="https://www.ti.com/lit/pdf/SLAZ759",
)

FROM_742 = """ADC_ERR_05 CPU_ERR_02 CPU_ERR_03 CPU_ERR_04 FCC_ERR_01 FLASH_ERR_04 FLASH_ERR_05
FLASH_ERR_08 I2C_ERR_05 I2C_ERR_06 I2C_ERR_07 I2C_ERR_08 I2C_ERR_09 I2C_ERR_10 I2C_ERR_13
I2C_ERR_15 PMCU_ERR_10 RST_ERR_01 RST_ERR_02 SPI_ERR_02 SPI_ERR_04 SPI_ERR_06 SPI_ERR_07
SPI_ERR_10 SYSCTL_ERR_02 SYSCTL_ERR_03 SYSCTL_ERR_04 SYSCTL_ERR_05 SYSCTL_ERR_06 SYSOSC_ERR_01
SYSOSC_ERR_02 SYSOSC_ERR_05 TIMER_ERR_04 TIMER_ERR_06 TIMER_ERR_07 UART_ERR_01 UART_ERR_02
UART_ERR_04 UART_ERR_05 UART_ERR_06 UART_ERR_07 UART_ERR_08 UART_ERR_10 UART_ERR_11""".split()
FROM_741 = ["FLASH_ERR_03", "I2C_ERR_04"]
FROM_753 = ["CLK_ERR_02"]
FROM_758 = ["AES_ERR_01", "DMA_ERR_02", "KEYSTORE_ERR_01", "PMCU_ERR_12", "SYSCTL_ERR_01"]

OVERRIDE = dict(N758["OVERRIDE"])
# SLAZ759 words this workaround more broadly than SLAZ742.
OVERRIDE["SYSOSC_ERR_02"] = {
    5: "Do not combine FCL, MFCLK, those low-power modes and asynchronous fast-clock requests.",
}

NEW = {
 "FLASH_ERR_09": ("flash", "BANK1 static write protection does not stop a bank erase on MSPM0L1116",
  "On MSPM0L1116 (not MSPM0L1117), a bank erase can erase BANK1 despite static write protection, with the swap policy disabled or with it enabled and USEUPPER at 0.",
  ["MSPM0L1116", "BANK1 static write protection", "Bank erase of BANK1", "Swap policy disabled, or enabled with USEUPPER = 0"],
  "Erase BANK1 sector by sector instead of with a bank erase, or use the largest flash device of the family.",
  "static", "data_corruption", ["write-protection", "bank-erase"], {"parts": ["MSPM0L1116"]}),
 "GPIO_ERR_05": ("gpio", "CPU writes to DOUTTGL can be lost during a DMA transfer",
  "The DMAMASK setting is wrongly applied to CPU writes to DOUTTGL while a DMA transfer runs, so those writes can be missed.",
  ["CPU writes GPIO DOUTTGL", "Concurrent DMA transfer"],
  "Set the DMAMASK bit for the target DOUTTGL bit before CPU writes, set DMAMASK to 0xFFFFFFFF at init when no DMA writes the GPIO, and do not let DMA and the CPU both write DOUTTGL of the same GPIO module.",
  "static", "functional", ["dma", "dmamask", "douttgl"], {}),
 "GPIO_ERR_06": ("gpio", "CPU writes to DOUT, DOUTSET and DOUTCLR can be lost during a DMA transfer",
  "CPU accesses to DOUT, DOUTSET and DOUTCLR are blocked while a DMA transfer runs, so the CPU's changes can be missed.",
  ["CPU writes GPIO DOUT, DOUTSET or DOUTCLR", "Concurrent DMA transfer"],
  "Do the same set, clear and write operations through DOUTTGL31_0 instead, following the GPIO_ERR_05 restrictions.",
  "static", "functional", ["dma", "dmamask"], {}),
 "PMCU_ERR_14": ("dma", "GPIO-triggered DMA waits for a wake-up in low-power modes with FCL on",
  "With FCL enabled in STOP2, STANDBY0 or STANDBY1, a DMA transfer triggered by a GPIO event does not start until some event or interrupt wakes the device, which raises power use.",
  ["FCL enabled", "STOP2, STANDBY0 or STANDBY1", "DMA triggered by a GPIO event"],
  "Start the DMA transfer in software from a GPIO interrupt and go back to low power after the ISR.",
  "static", "functional", ["gpio-event", "fcl", "low-power"], {}),
 "SPI_ERR_05": ("spi", "Peripheral receive timeout fires regardless of RX FIFO contents",
  "The RXTIMEOUT counter starts when the SPI clock stops, so the RTOUT interrupt fires whether or not the RX FIFO holds data, unlike the reference manual.",
  ["Peripheral mode with RXTIMEOUT enabled"],
  "Keep reloading CTL1.RXTIMEOUT while the RX FIFO is empty and let it count only after data arrives.",
  "static", "functional", ["timeout"], {}),
 "SYSCTL_ERR_10": ("power", "Wake-up takes about 10 us longer after low-power entry with a 4 MHz ULPCLK",
  "When a mode such as STOP0 is entered with ULPCLK at 4 MHz, the wake-up takes about 10 us longer than typical.",
  ["Low-power entry (for example STOP0) with ULPCLK at 4 MHz"],
  "Wake to RUN0 first, then enter the low-power mode.",
  "static", "performance", ["wake-up", "latency"], {}),
 "SYSOSC_ERR_04": ("clock", "SYSOSC accuracy degrades in FCL ON mode",
  "In FCL ON mode, SYSOSC accuracy can drop by up to +/-3 % because of noise from peripherals running at harmonics of 4 MHz.",
  ["SYSOSC FCL ON", "Peripherals clocked at multiples of 4 MHz"],
  None, "static", "functional", ["fcl", "accuracy"], {}),
}


def main():
    rows = []
    for advs, base in ((FROM_742, B742), (FROM_741, B741)):
        for adv in advs:
            row = list(base[adv])
            for i, v in OVERRIDE.get(adv, {}).items():
                row[i] = v
            row[9] = {}
            rows.append(tuple(row))
    rows += [(a,) + tuple(N753[a][:8]) + ({},) for a in FROM_753]
    rows += [(a,) + tuple(N758["NEW"][a][:8]) + ({},) for a in FROM_758]
    rows += [(a,) + row for a, row in NEW.items()]
    rows.sort(key=lambda r: (r[0].split("_ERR_")[0], r[0]))
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows:
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0l111x-{per}-{slug}", vendor_ref=adv, vendor="ti",
                   family="mspm0l111x", part_numbers=ex.get("parts", PARTS),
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
        out.append(rec)
    assert len(out) == len({r["id"] for r in out}) == 59, len(out)
    head = """# MSPM0L111x errata from TI SLAZ759B (2026-07-31).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# The functional advisory table has one column, "Rev A, B", and marks all 59
# advisories; there are no debug-only advisories. FLASH_ERR_09 names
# MSPM0L1116 as the affected part, so its record lists only that part.
"""
    path = pathlib.Path("data/ti/mspm0l111x/errata-slaz759.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


main()
