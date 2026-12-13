"""TI SLAZ763B (MSPM0H3215, MSPM0H3216) advisories, read on 2026-12-13 through
a web text extractor. Shared advisories were compared with SLAZ742H and
SLAZ758E text and reuse those summaries where the text matches. Writes
data/ti/mspm0h/errata-slaz763.yaml."""

import pathlib
import yaml

HERE = pathlib.Path(__file__).parent


def load(name):
    ns = {"__file__": str(HERE / name)}
    exec((HERE / name).read_text().split("\ndef main")[0], ns)
    return ns


B742 = {row[0]: row for row in load("slaz742.py")["R"]}
N758 = load("slaz758.py")["NEW"]

PARTS = ["MSPM0H3215", "MSPM0H3216"]
ALL = ["A"]
SRC = dict(
    document_id="SLAZ763",
    document_revision="B",
    date="2026-02-28",
    title="MSPM0H3215, MSPM0H3216 Microcontrollers Errata",
    url="https://www.ti.com/lit/pdf/SLAZ763",
)

FROM_742 = """CPU_ERR_02 CPU_ERR_03 FLASH_ERR_02 FLASH_ERR_04 FLASH_ERR_05 FLASH_ERR_08
GPIO_ERR_04 I2C_ERR_04 I2C_ERR_05 I2C_ERR_06 I2C_ERR_07 I2C_ERR_08 I2C_ERR_09 I2C_ERR_10
I2C_ERR_13 SPI_ERR_04 SPI_ERR_05 SPI_ERR_06 SPI_ERR_07 SYSCTL_ERR_02 SYSCTL_ERR_03
SYSOSC_ERR_02 TIMER_ERR_04 TIMER_ERR_06 TIMER_ERR_07 UART_ERR_01 UART_ERR_02 UART_ERR_04
UART_ERR_05 UART_ERR_06 UART_ERR_07 UART_ERR_08 UART_ERR_10 UART_ERR_11""".split()
FROM_758 = ["GPIO_ERR_08", "SYSCTL_ERR_01"]

NEW = {
 "LFXT_ERR_03": ("gpio", "PA26 and PA27 cannot be used as I/O when LFXT uses PA3 and PA4",
  "In the DGS28, RGE, RHB, RGZ and PT packages LFXIN and LFXOUT are only on PA3 and PA4, and enabling LFXT stops PA26 and PA27 from working through IOMUX.",
  ["DGS28, RGE, RHB, RGZ or PT package", "LFXT enabled", "PA26 or PA27 used as I/O"],
  "Do not use PA26 or PA27 for I/O when LFXT is in use.",
  "static", "functional", ["lfxt", "iomux"], {}),
 "LFXT_ERR_04": ("clock", "About 5 mA leakage when LFXT is enabled with PA26 floating",
  "In the same packages, enabling LFXT while PA26 floats can draw about 5 mA from the VDD pin.",
  ["DGS28, RGE, RHB, RGZ or PT package", "LFXT enabled", "PA26 left floating"],
  "Tie PA26 to GND or VDD on the board.",
  "static", "performance", ["lfxt", "leakage", "power-consumption"], {}),
 "PMCU_ERR_13": ("power", "Device can hang on wake-up from STOP2 or STANDBY0",
  "A prefetch still pending on entry to STOP2 or STANDBY can keep the device from resuming on wake-up when the WFI instruction is not word-aligned and flash runs at 2 wait states; DMA and pending interrupts are then not serviced either.",
  ["Entry to STOP2 or STANDBY with the prefetcher enabled", "WFI not word-aligned", "Flash at 2 wait states"],
  "Disable the prefetcher and read a shutdown store register before low-power entry, which blocks new prefetches and lets the pending one finish.",
  "static", "hang_or_reset", ["prefetch", "low-power", "wake-up"], {}),
 "RST_ERR_01": ("reset", "Short NRST pulse can be missed after LFCLK_IN is disabled",
  "With LFCLK sourced from LFCLK_IN and LFCLK_IN then disabled, an NRST pulse shorter than 608 us can go undetected and leave the device stuck in reset.",
  ["LFCLK sourced from LFCLK_IN", "LFCLK_IN disabled", "NRST pulse shorter than 608 us"],
  "Keep NRST pulses longer than 608 us.",
  "static", "hang_or_reset", ["nrst", "lfclk-in"], {}),
 "SWD_ERR_01": ("debug", "SWCLK pin draws extra current when left floating",
  "On devices without an internal pull-down on SWCLK, the pin floats and draws more current.",
  ["SWCLK not driven by a debug probe", "No pull-down on SWCLK"],
  "At start-up set PIPU in the pin's PINCM to 1, or switch the pin to GPIO or another function through PF in PINCM, or add an external pull-down near SWCLK.",
  "static", "performance", ["swclk", "power-consumption"], {}),
}


def main():
    rows = [tuple(B742[a][:9]) + ({},) for a in FROM_742]
    rows += [(a,) + tuple(N758[a][:8]) + ({},) for a in FROM_758]
    rows += [(a,) + row for a, row in NEW.items()]
    rows.sort(key=lambda r: (r[0].split("_ERR_")[0], r[0]))
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows:
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0h-{per}-{slug}", vendor_ref=adv, vendor="ti",
                   family="mspm0h", part_numbers=PARTS,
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
    assert len(out) == len({r["id"] for r in out}) == 41, len(out)
    head = """# MSPM0H3215 and MSPM0H3216 errata from TI SLAZ763B (2026-02-28).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# The functional advisory table has one column, "Rev A", and marks all 41
# advisories; there are no debug-only advisories. The sheet's device line
# reads "MSPMH03216", a typo for MSPM0H3216. SLAZ763 does not name the -Q1
# parts, so the revision map excludes them.
"""
    path = pathlib.Path("data/ti/mspm0h/errata-slaz763.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


main()
