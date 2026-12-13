"""TI SLAZ753D (MSPM0C1103/1104, MSPS003F3/F4) advisories, read on 2026-12-13
through a web text extractor. Shared advisories were compared with SLAZ741E
text and reuse those summaries where the text matches. Writes
data/ti/mspm0c/errata-slaz753.yaml."""

import pathlib
import yaml

src = pathlib.Path(__file__).with_name("slaz741.py").read_text()
ns = {}
exec(src.split("\ndef main")[0], ns)
BASE = {row[0]: row for row in ns["R"]}

PARTS = ["MSPM0C110x", "MSPS003Fx"]
ALL = ["B", "C", "D"]
SRC = dict(
    document_id="SLAZ753",
    document_revision="D",
    date="2026-07-30",
    title="MSPM0C1103, MSPM0C1104, MSPM0C1103-Q1, MSPM0C1104-Q1, MSPS003F3, MSPS003F4 Microcontrollers Errata",
    url="https://www.ti.com/lit/pdf/SLAZ753",
)
SHARED = """ADC_ERR_05 CPU_ERR_01 CPU_ERR_02 CPU_ERR_03 CPU_ERR_04 CRC/CRCP_ERR_01 FCC_ERR_01
FLASH_ERR_03 FLASH_ERR_05 FLASH_ERR_06 FLASH_ERR_08 GPIO_ERR_03 GPIO_ERR_04 I2C_ERR_03 I2C_ERR_04
I2C_ERR_05 I2C_ERR_06 I2C_ERR_07 I2C_ERR_08 I2C_ERR_09 I2C_ERR_10 I2C_ERR_13 I2C_ERR_15 RST_ERR_01
SPI_ERR_03 SPI_ERR_04 SPI_ERR_05 SPI_ERR_06 SPI_ERR_07 SPI_ERR_10 SYSCTL_ERR_03 SYSCTL_ERR_05
SYSCTL_ERR_06 SYSOSC_ERR_02 SYSOSC_ERR_04 SYSOSC_ERR_05 SYSOSC_ERR_06 TIMER_ERR_01 TIMER_ERR_04
TIMER_ERR_06 TIMER_ERR_07 UART_ERR_01 UART_ERR_02 UART_ERR_04 UART_ERR_05 UART_ERR_06 UART_ERR_07
UART_ERR_08 UART_ERR_09 UART_ERR_10 UART_ERR_11""".split()

NEW = {
 "ADC_ERR_09": ("adc", "ADC offset calibration must be applied by software",
  "The device does not apply the factory ADC offset calibration correctly, so results carry an offset error unless the application corrects it.",
  ["ADC conversions where offset matters"],
  "Read the int16 offset at 0x41C40040 in the factory region (DL_FactoryRegion_getADCOffset or DL_ADC12_getADCOffsetCalibration scales it to the reference), add it to each result and clamp to 0-4095, or apply it to window comparator thresholds.",
  "static", "data_corruption", ["calibration", "offset"], {}),
 "CLK_ERR_02": ("clock", "MFCLK comes from BUSCLK when HFCLK_IN drives HFCLK and HSCLK",
  "When HSCLK is sourced only from HFCLK and HFCLK_IN is the HFCLK source, MFCLK runs from BUSCLK instead of 4 MHz.",
  ["HFCLK_IN as HFCLK source", "HSCLK sourced from HFCLK", "Peripherals clocked from MFCLK"],
  None, "static", "functional", ["mfclk", "hfclk-in"], {}),
 "GPIO_ERR_09": ("gpio", "DMA writes to DOUT ignore DMAMASK",
  "DMA writes to the GPIO DOUT register change all pins regardless of the DMAMASK setting, so masking is not available for DMA.",
  ["DMA writes to GPIO DOUT with DMAMASK set"],
  "Make the values DMA writes to DOUT change only the intended pins; do not rely on DMAMASK.",
  "static", "functional", ["dma", "dmamask"], {}),
 "SYSCTL_ERR_07": ("power", "Unexpected BOR reset cycles in RUN2/SLEEP2 with FCL enabled",
  "With FCL enabled in RUN2 or SLEEP2, using the BOR1, BOR2 or BOR3 monitor causes unexpected 5 ms BOR reset cycles.",
  ["BOR1, BOR2 or BOR3 threshold", "FCL enabled", "RUN2 or SLEEP2"],
  "When using the BOR1 to BOR3 monitor, do not enable FCL while running in RUN2 or SLEEP2.",
  "static", "hang_or_reset", ["bor", "fcl"], {}),
}
# GPIO_ERR_03 is in the functional table under "Rev B, C, D" and in the
# debug-only table under "Rev A, C, D"; section 5 has no revision A.
EXTRA = {"GPIO_ERR_03": {"unverified": ["affected_silicon_revisions"]}}


def main():
    rows = []
    for adv in SHARED:
        _, per, title, summ, trig, wa, det, imp, tags, _ex = BASE[adv]
        rows.append((adv, per, title, summ, trig, wa, det, imp, tags, EXTRA.get(adv, {})))
    for adv, row in NEW.items():
        rows.append((adv,) + row)
    order = {a: i for i, a in enumerate(sorted(SHARED + list(NEW), key=lambda a: (a.split("_ERR_")[0], a)))}
    rows.sort(key=lambda r: order[r[0]])
    out = []
    for adv, per, title, summ, trig, wa, det, imp, tags, ex in rows:
        slug = adv.lower().replace("/", "-").replace("_", "-")
        rec = dict(id=f"ti-mspm0c-{per}-{slug}", vendor_ref=adv, vendor="ti", family="mspm0c",
                   part_numbers=PARTS, affected_silicon_revisions=ALL, fixed_in_revision=None,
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
    assert len(out) == len({r["id"] for r in out}) == 55, len(out)
    head = """# MSPM0C1103, MSPM0C1104 and MSPS003F3/F4 errata from TI SLAZ753D (2026-07-30).
# Summaries are our own words; read the cited advisory before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# SLAZ753 also covers MSPM0C1103-Q1 and MSPM0C1104-Q1; those part numbers start
# with the same characters, so the patterns below match them too.
# The functional advisory table has one column, "Rev B, C, D", and marks every
# advisory, so each record lists B, C and D. GPIO_ERR_03 is also listed in the
# debug-only table under "Rev A, C, D", though section 5 knows no revision A;
# its revisions are marked unverified.
"""
    path = pathlib.Path("data/ti/mspm0c/errata-slaz753.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        f.write(head)
        yaml.safe_dump(dict(schema_version="0.2", kind="errata", records=out), f,
                       sort_keys=False, allow_unicode=True, width=100)
    print(len(out))


main()
