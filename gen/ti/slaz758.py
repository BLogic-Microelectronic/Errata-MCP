"""TI SLAZ758E (MSPM0G351x, MSPM0G151x, MSPM0G3529-Q1) advisories, read on
2026-12-13 through a web text extractor. Shared advisories were compared with
SLAZ742H (and SLAZ741E for FLASH_ERR_03) and reuse those summaries where the
text matches. Writes data/ti/mspm0g351x/errata-slaz758.yaml."""

import pathlib
import yaml

HERE = pathlib.Path(__file__).parent


def load(name):
    ns = {}
    exec((HERE / name).read_text().split("\ndef main")[0], ns)
    return {row[0]: row for row in ns["R"]}


B742 = load("slaz742.py")
B741 = load("slaz741.py")

PARTS = ["MSPM0G351x", "MSPM0G151x", "MSPM0G3529"]
ALL = ["A", "C", "D"]
UNV = ["affected_silicon_revisions"]
SRC = dict(
    document_id="SLAZ758",
    document_revision="E",
    date="2026-07-28",
    title="MSPM0G351x, MSPM0G151x, MSPM0G351x-Q1, MSPM0G3529-Q1 Microcontrollers Errata",
    url="https://www.ti.com/lit/pdf/SLAZ758",
)

FROM_742 = """ADC_ERR_06 CPU_ERR_02 CPU_ERR_03 CPU_ERR_04 DAC_ERR_01 FCC_ERR_01 FLASH_ERR_04
FLASH_ERR_05 FLASH_ERR_08 GPIO_ERR_03 GPIO_ERR_04 GPIO_ERR_06 I2C_ERR_04 I2C_ERR_05 I2C_ERR_06
I2C_ERR_07 I2C_ERR_08 I2C_ERR_09 I2C_ERR_10 I2C_ERR_13 I2C_ERR_15 MATHACL_ERR_01 MATHACL_ERR_02
PMCU_ERR_10 RST_ERR_01 RST_ERR_02 RTC_ERR_01 SPI_ERR_02 SPI_ERR_04 SPI_ERR_05 SPI_ERR_06
SPI_ERR_07 SPI_ERR_10 SYSCTL_ERR_02 SYSCTL_ERR_03 SYSCTL_ERR_04 SYSCTL_ERR_05 SYSCTL_ERR_06
SYSOSC_ERR_01 SYSOSC_ERR_02 SYSOSC_ERR_04 SYSOSC_ERR_05 SYSOSC_ERR_06 SYSPLL_ERR_01 TIMER_ERR_04
TIMER_ERR_06 TIMER_ERR_07 UART_ERR_01 UART_ERR_04 UART_ERR_05 UART_ERR_06 UART_ERR_07
UART_ERR_08 UART_ERR_10 UART_ERR_11 VREF_ERR_04""".split()
FROM_741 = ["FLASH_ERR_03"]

# Where SLAZ758 words a shared advisory differently, the fields below replace
# the reused ones (index: 3 description, 5 workaround).
OVERRIDE = {
    "RST_ERR_02": {
        3: "At power-up, an NRST release within 200 ns of the first LFOSCGOOD rising edge can leave the device stuck in reset.",
        5: "Let NRST rise fast enough (the sheet suggests a 1 kOhm pull-up with 10 nF) to reach 90 % of VDD at least 50 us before LFOSCGOOD can first assert, or hold NRST low for at least 2.0 ms from the start of the VDD ramp with an external reset controller.",
    },
    "SYSPLL_ERR_01": {
        5: "Check the PLL output with the FCC against LFCLK (for 80 MHz the sheet accepts counts of about 2318 to 2563) and, if it is out of range, toggle SYSPLLEN from 0 to 1 and check again.",
    },
}

NEW = {
 "ADC_ERR_10": ("adc", "ADC results can swap MEMRES registers while PA15, PA18, PA21 or PA22 toggle",
  "In repeat sequence mode, toggling PA15, PA18, PA21 or PA22 when a conversion starts can put results in the wrong MEMRES register; in repeat mode the last MEMRES result may show up in MEMRES0.",
  ["ADC repeat sequence or repeat mode", "PA15, PA18, PA21 or PA22 switching at 12 kHz or faster"],
  "Do not switch signals at 12 kHz or faster on PA15, PA18, PA21 or PA22 while the ADC converts.",
  "static", "data_corruption", ["memres", "sequence"], {"unverified": UNV}),
 "AES_ERR_01": ("crypto", "AES Saved Context Ready interrupt is not generated",
  "The AES Saved Context Ready interrupt does not fire, although it should after any AES register read or write.",
  ["Software waits for the AES Saved Context Ready interrupt"],
  "Poll the Saved Context Ready status bit in the AES CTRL register instead of using the interrupt.",
  "static", "functional", ["aes", "interrupt"], {}),
 "AES_ERR_02": ("crypto", "AES DMA transfers do not complete when MCLK comes from SYSPLL",
  "With MCLK sourced from SYSPLL and MCLK different from ULPCLK, DMA operations triggered by the AES do not complete.",
  ["AES used with DMA triggers", "MCLK from SYSPLL", "MCLK different from ULPCLK"],
  "There is no fix for AES DMA triggers in this clock setup; use software-triggered DMA transfers or drive the AES from the CPU or interrupts.",
  "static", "functional", ["aes", "dma", "syspll"], {}),
 "DMA_ERR_02": ("dma", "DMA transfers between 64-bit and 128-bit widths fail",
  "DMA transfers from a 128-bit source to a 64-bit destination, or from 64-bit to 128-bit, do not complete correctly.",
  ["DMA transfer with 64-bit and 128-bit source and destination widths mixed"],
  "Use matching widths only (64-bit to 64-bit or 128-bit to 128-bit).",
  "static", "data_corruption", ["transfer-width"], {}),
 "FLASH_ERR_01": ("flash", "FACTORY region access faults at 2 flash wait states",
  "Reading the FACTORY region with the flash set to 2 wait states, which is required above 32 MHz MCLK, causes a HardFault.",
  ["Flash at 2 wait states (MCLK above 32 MHz)", "Access to the FACTORY region"],
  "Read the FACTORY region with MCLK at 32 MHz or less (0 or 1 wait state) and keep values needed later, such as the temperature sensor calibration, in SRAM, MAIN or DATA flash.",
  "static", "hang_or_reset", ["factory-region", "wait-states", "hardfault"], {}),
 "FLASH_ERR_09": ("flash", "BANK1 static write protection does not stop a bank erase under some swap settings",
  "On parts smaller than the largest flash size, a bank erase can erase BANK1 despite static write protection, with the swap policy disabled and USEUPPER (SECCFG FLBANKSWP) at 0 or 1, or with the swap policy enabled and USEUPPER at 0.",
  ["Device below the maximum flash size", "BANK1 static write protection", "Bank erase of BANK1", "Listed swap policy and USEUPPER settings"],
  "Erase BANK1 sector by sector instead of with a bank erase, or use the largest flash device of the family.",
  "static", "data_corruption", ["write-protection", "bank-erase"], {}),
 "GPIO_ERR_08": ("gpio", "GPIOs can trigger a fast wake from low-power mode even when not configured for it",
  "In low-power mode, GPIOs can request a fast wake regardless of the FASTWAKE register or pin setup; a pin with fast wake (for example PA2) wakes on any toggle, and glitches that communication peripherals filter out can also cause a wake.",
  ["Low-power mode", "GPIO activity or glitches on pins"],
  "Disable fast wake for the pin (DL_GPIO_disableFastWakePins) or globally (DL_GPIO_disableGlobalFastWake), or set BLOCKASYNCALL in SYSCTL SYSOSCCFG.",
  "static", "functional", ["fastwake", "low-power"], {}),
 "KEYSTORE_ERR_01": ("crypto", "KEYSTORE STATUS.STAT reads 0 or 1 without any key access",
  "STATUS.STAT resets to 1 but reads 0 in several cases: debugger reads after reset, CPU reads after the first one, and reads that follow a read of another KEYSTORE register.",
  ["Software or a debugger reads KEYSTORE STATUS.STAT"],
  "Treat STATUS.STAT = 0 as no error, and read STATUS.VALID to see whether a slot holds a key.",
  "static", "cosmetic", ["keystore", "status"], {}),
 "PMCU_ERR_09": ("power", "RSTCAUSE reads 0xC after a POR when NRST releases after LFOSCGOOD",
  "If NRST deasserts after the LFOSCGOOD rising edge, RSTCAUSE reads 0xC instead of 0x1 (power-up), 0x2 (IWDT POR or NRST held low over 1 s) or 0x3 (software POR).",
  ["POR", "NRST released after LFOSCGOOD asserts"],
  "At power-up, size the NRST RC filter (for example 1 kOhm with 10 nF) so NRST reaches 90 % of VDD at least 50 us before the 250 us minimum LFOSCGOOD assertion; to tell causes apart, write a non-zero value to a SHUTDNSTOREx register after reading RSTCAUSE: on 0xC, cleared data means a POR and kept data a BOR.",
  "static", "functional", ["reset-cause", "nrst"], {}),
 "PMCU_ERR_11": ("power", "Short NRST pulse waking from Shutdown gives a wrong RSTCAUSE",
  "When the device is in Shutdown after WFI and is woken by an NRST pulse shorter than 1 s, RSTCAUSE does not show the expected 0x05.",
  ["Shutdown mode entered with WFI", "Wake by NRST pulse shorter than 1 s"],
  None, "documentation_only", "cosmetic", ["reset-cause", "shutdown"], {}),
 "PMCU_ERR_12": ("power", "BOR cold boot threshold can reach 1.65 V",
  "The BOR cold boot specification may be violated, with a maximum of 1.65 V.",
  ["Cold boot with VDD near the BOR threshold"],
  "Keep VDD above 1.65 V when cold booting.",
  "documentation_only", "hang_or_reset", ["bor", "cold-boot"], {}),
 "SRAM_ERR_03": ("ram", "SRAM parity and ECC are not supported on revision A",
  "Revision A devices do not support SRAM parity or ECC, so those features must not be used on them.",
  ["Revision A silicon", "SRAM parity or ECC enabled"],
  None, "revision_check", "functional", ["parity", "ecc"], {"revs": ["A"]}),
 "SYSCTL_ERR_01": ("system", "Software POR reports the NRST POR cause",
  "A software POR started by writing the key to LFSSRST sets RSTCAUSE to 0x2 (NRST-triggered POR) instead of 0x3.",
  ["Software POR through LFSSRST", "Software checks RSTCAUSE"],
  None, "documentation_only", "cosmetic", ["reset-cause"], {}),
 "SYSOSC_ERR_07": ("clock", "SYSOSC at 4 MHz is out of specification in FCL_ON mode with the internal ROSC",
  "With FCL_ON and the internal ROSC, SYSOSC at 4 MHz deviates beyond the datasheet limit because a wrong trim value is loaded.",
  ["SYSOSC at 4 MHz", "FCL_ON with internal ROSC"],
  "Run SYSOSC at 32 MHz and divide by 8 (MDIV = 8) to get a 4 MHz bus clock.",
  "static", "functional", ["fcl", "accuracy"], {}),
}
# Two marks in Table 1-1 that could not be placed in columns from the text,
# or one mark (PMCU_ERR_10): recorded as A, C and D, unverified.
EXTRA = {a: {"unverified": UNV} for a in ["ADC_ERR_10", "RTC_ERR_01", "SYSPLL_ERR_01", "PMCU_ERR_10"]}


def main():
    rows = []
    for advs, base in ((FROM_742, B742), (FROM_741, B741)):
        for adv in advs:
            row = list(base[adv])
            for i, v in OVERRIDE.get(adv, {}).items():
                row[i] = v
            row[9] = EXTRA.get(adv, {})
            rows.append(tuple(row))
    for adv, row in NEW.items():
        rows.append((adv,) + row)
    rows.sort(key=lambda r: (r[0].split("_ERR_")[0], r[0]))
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows:
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0g351x-{per}-{slug}", vendor_ref=adv, vendor="ti",
                   family="mspm0g351x", part_numbers=PARTS,
                   affected_silicon_revisions=ex.get("revs", ALL), fixed_in_revision=None,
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
    assert len(out) == len({r["id"] for r in out}) == 71, len(out)
    head = """# MSPM0G351x, MSPM0G151x and MSPM0G3529 errata from TI SLAZ758E (2026-07-28).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# SLAZ758 also covers MSPM0G351x-Q1 and MSPM0G3529-Q1; those part numbers start
# with the same characters, so the patterns below match them too.
# Affected revisions come from Table 1-1 (columns Rev A, Rev C and Rev D).
# ADC_ERR_10, RTC_ERR_01 and SYSPLL_ERR_01 have two marks and PMCU_ERR_10 one
# mark that could not be placed in columns from the extracted text; they are
# recorded as A, C and D with revisions unverified. SRAM_ERR_03 applies to
# revision A only, as its text says. GPIO_ERR_03 comes from the debug-only
# table (Rev A, C, D). UART_ERR_02 is listed without marks and noted as not
# affecting this device, so it has no record.
"""
    path = pathlib.Path("data/ti/mspm0g351x/errata-slaz758.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


main()
