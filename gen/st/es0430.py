"""Draft ES0430 (STM32G474xx) records: ES0431 summaries reused where both sheets
were read side by side (2026-12-13), plus new entries. Writes the data file."""

import copy
import sys

import yaml

sys.path.insert(0, "gen/st")
import es0431  # noqa: E402

PARTS = ["STM32G474xx"]
SRC = dict(
    document_id="ES0430",
    document_revision="10",
    date="2026-11-02",
    title="STM32G471xx/473xx/474xx/483xx/484xx device errata",
    url="https://www.st.com/resource/en/errata_sheet/es0430-stm32g471xx473xx474xx483xx484xx-device-errata-stmicroelectronics.pdf",
)
PREFIX = "st-stm32g4-474"

# ES0430 section -> ES0431 section
MAP = {
    "2.2.1": "2.2.1",
    "2.2.3": "2.2.2",
    "2.2.4": "2.2.3",
    "2.2.5": "2.2.5",
    "2.2.6": "2.2.6",
    "2.2.7": "2.2.7",
    "2.2.8": "2.2.8",
    "2.2.9": "2.2.9",
    "2.3.1": "2.3.1",
    **{f"2.4.{i}": f"2.4.{i}" for i in range(1, 5)},
    **{f"2.7.{i}": f"2.5.{i}" for i in range(1, 12)},
    "2.9.1": "2.6.1",
    "2.10.1": "2.7.1",
    **{f"2.12.{i}": f"2.8.{i}" for i in range(1, 6)},
    **{f"2.13.{i}": f"2.9.{i}" for i in range(1, 4)},
    **{f"2.14.{i}": f"2.10.{i}" for i in range(1, 6)},
    **{f"2.15.{i}": f"2.11.{i}" for i in range(1, 7)},
    **{f"2.16.{i}": f"2.12.{i}" for i in range(1, 5)},
    "2.17.1": "2.13.1",
    "2.18.1": "2.14.1",
    "2.18.2": "2.14.2",
    "2.19.1": "2.15.1",
    "2.19.2": "2.15.2",
    "2.20.1": "2.16.1",
    "2.20.2": "2.16.2",
    "2.21.1": "2.17.1",
    "2.21.2": "2.17.2",
}
OVERRIDE = {
    "2.9.1": dict(
        summary="On revisions Z and Y the comparator was not fully tested, so its offset voltage can fall outside the datasheet; the sheet gives replacement limits of -20 mV to 3 mV.",
        ex={},
    ),
    "2.10.1": dict(
        summary="In non-inverting PGA mode, fast edges on the GPIO that carries VINM0 (PA3, PA5, PB2, PB10, PB15 and PA1 for OPAMP1 to OPAMP6) couple into the inverting input and the disturbance is amplified by the gain.",
        trig=[
            "OPAMP in internal non-inverting PGA mode",
            "Fast edges on the VINM0 pin of that OPAMP",
        ],
    ),
    "2.7.11": dict(
        summary="When conversions, sampling included, overlap on different ADC instances, one instance can lower the accuracy of another, except in the clock and prescaler set-ups the sheet lists.",
        wa="Sequence the instances so conversions do not overlap, or use one of the concurrent configurations the sheet lists.",
    ),
}
NEW = [
    (
        "2.2.2",
        "AAA",
        "flash",
        "dcache-read-while-write",
        "Data cache can be corrupted by read-while-write in dual-bank mode",
        "In dual-bank mode with the data cache on, reading data or code from one flash bank while the other is written can corrupt the cache during its update, and later hits return wrong data.",
        [
            "Dual-bank flash mode",
            "Data cache enabled (DCEN)",
            "Writing one bank while reading from the other",
        ],
        "Before any flash write, clear DCEN; afterwards reset the cache by setting then clearing DCRST and enable it again.",
        "static",
        "data_corruption",
        ["dual-bank", "data-cache", "read-while-write"],
    ),
    (
        "2.5.1",
        "NNN",
        "fsmc",
        "sync-burst-dummy-reads",
        "FMC inserts dummy reads at the end of synchronous bursts",
        "Each burst read from a synchronous memory ends with two extra dummy reads; the FMC discards them and nothing fails, but memories with read side effects see the extra accesses.",
        ["Burst read from a synchronous memory"],
        None,
        "documentation_only",
        None,
        ["synchronous-memory"],
    ),
    (
        "2.5.2",
        "AAA",
        "fsmc",
        "nand-busy-wrong-data",
        "Wrong data read from a NAND that is still busy",
        "If R/B (on NWAIT) goes active as chip select is released after a read command, the NAND controller can miss it and sample wrong data when MEMSET is 0x00 or ATTHOLD is 0x00 or 0x01.",
        [
            "NAND flash with R/B connected to NWAIT",
            "MEMSET = 0x00, or ATTHOLD = 0x00 or 0x01",
        ],
        "Set MEMSET above 0x00 or ATTHOLD above 0x01.",
        "static",
        "data_corruption",
        ["nand"],
    ),
    (
        "2.5.3",
        "AAA",
        "fsmc",
        "psram-fifo-write-corruption",
        "Specific write FIFO sequence to synchronous PSRAM corrupts a byte",
        "With the FMC write FIFO on, a burst write that fills the FIFO, a FIFO address rollover, a single byte written to the burst's first FIFO location and further data written while that byte is sent can corrupt that byte or the next one.",
        [
            "FMC write FIFO enabled",
            "Synchronous PSRAM written with bursts mixed with single-byte writes",
        ],
        "Use asynchronous write mode or disable the write FIFO.",
        "static",
        "data_corruption",
        ["psram", "write-fifo"],
    ),
    (
        "2.6.1",
        "PPP",
        "qspi",
        "indirect-read-data-only-hang",
        "QUADSPI hangs on an indirect read with only the data phase",
        "In indirect read mode with only the data phase enabled, the QUADSPI hangs with BUSY stuck high until an abort.",
        [
            "Indirect read mode",
            "Instruction, address, alternate and dummy phases all disabled",
        ],
        "Add a dummy phase of at least two cycles.",
        "static",
        "hang_or_reset",
        ["quadspi"],
    ),
    (
        "2.6.2",
        "PPP",
        "qspi",
        "ccr-cleared-hang",
        "QUADSPI hangs when QUADSPI_CCR is written with zero",
        "Writing 0x00000000 to QUADSPI_CCR leaves the QUADSPI hung with BUSY set, and an abort does not release it.",
        ["QUADSPI_CCR written with 0x00000000"],
        "Clear and then set EN in QUADSPI_CR.",
        "static",
        "hang_or_reset",
        ["quadspi"],
    ),
    (
        "2.6.3",
        "AAA",
        "qspi",
        "internal-timing-criticality",
        "QUADSPI internal timing can make the peripheral fail",
        "An internal timing weakness can cause a general QUADSPI failure; the sheet gives a register sequence to run after reset and whenever leaving memory-mapped mode.",
        ["After reset, or when switching from memory-mapped mode to another mode"],
        "Run the sheet's sequence: disable and wait for BUSY to clear, write the given values to QUADSPI_CR and twice to QUADSPI_CCR, disable again within 127 kernel clocks of the first CCR write, wait for BUSY, then restore the registers.",
        "static",
        "hang_or_reset",
        ["quadspi"],
    ),
    (
        "2.6.4",
        "PPP",
        "qspi",
        "memory-mapped-last-byte-fails",
        "Memory-mapped read of the last byte of the QUADSPI region fails",
        "A memory-mapped read of the last byte of the region set by FSIZE in QUADSPI_DCR always returns 0x00, and reading it again stalls the bus.",
        ["Memory-mapped mode", "Read of the last byte of the FSIZE region"],
        "Size FSIZE with margin so the last byte is never read, abort after such a read, or read the last byte in indirect mode.",
        "static",
        "data_corruption",
        ["quadspi", "memory-mapped"],
    ),
    (
        "2.8.1",
        "PPP",
        "vrefbuf",
        "disturbed-by-gpios",
        "VREF+ from VREFBUF disturbed by some toggling GPIOs",
        "While VREFBUF drives VREF+, toggling PB10, PB11, PB13, PB14 or PD14 disturbs its output on revisions Z and Y; on revision X only PB10 and PB13 do.",
        [
            "VREFBUF enabled",
            "PB10, PB11, PB13, PB14 or PD14 toggling (PB10 or PB13 on revision X)",
        ],
        "Keep those pins static low: push-pull output driven low, or input or open-drain tied to ground.",
        "static",
        "functional",
        ["vrefbuf", "vref"],
    ),
    (
        "2.11.1",
        "PPP",
        "timer",
        "hrtim-spurious-update-up-down",
        "HRTIM spurious update event in up-down counting mode",
        "In up-down counting with ROM[1:0] = 2 and TxREPU, TxRSTU or RSYNCU set, a counter reset also produces an update event, possibly during a register write, which can set or reset outputs unexpectedly.",
        [
            "HRTIM up-down counting with ROM[1:0] = 2",
            "TxREPU, TxRSTU or RSYNCU set",
            "Counter reset",
        ],
        "Disable updates with MUDIS and TxUDIS in HRTIM_CR1 around expected resets, or leave those bits clear and update by software with MSWU and TxSWU.",
        "static",
        "functional",
        ["hrtim", "up-down"],
    ),
    (
        "2.11.2",
        "AAA",
        "timer",
        "hrtim-burst-restart-from-crest",
        "HRTIM counter restarts from the crest after a burst idle period",
        "In burst mode with up-down counting, if the idle period starts at the crest or while counting down, the counter resumes counting down from the crest instead of up from zero.",
        [
            "HRTIM burst mode (TxBM set)",
            "Up-down counting (UDM set)",
            "Burst idle starts at the crest or during down-counting",
        ],
        "Trigger the burst so the idle period starts while counting up.",
        "static",
        "functional",
        ["hrtim", "burst-mode"],
    ),
    (
        "2.11.3",
        "AAA",
        "timer",
        "hrtim-greater-than-pwm-wrong-level",
        "HRTIM PWM output level wrong with greater-than comparison",
        "With GTCMP1 or GTCMP3 set and CKPSC below 6, a write to CMP1 or CMP3 exactly two clock cycles before a match, with a new value close to the old one, can set the PWM output to the wrong level.",
        [
            "GTCMP1 or GTCMP3 set in HRTIM_TIMxCR2",
            "CKPSC[2:0] below 6",
            "Compare value updated two cycles before a match",
        ],
        "Clear the CMP flag, write the value and read HRTIM_TIMxISR twice, repeating if CMP is set; or avoid updates at that moment or into the sensitive range; or use CKPSC above 5.",
        "static",
        "functional",
        ["hrtim", "pwm"],
    ),
]


def main():
    old = {}
    for sec, st, per, slug, title, summ, trig, wa, det, imp, tags, ex in es0431.R:
        old[sec] = dict(
            st=st,
            per=per,
            slug=slug,
            title=title,
            summary=summ,
            trig=trig,
            wa=wa,
            det=det,
            impact=imp,
            tags=tags,
            ex=ex,
        )
    rows = []
    for sec, osec in MAP.items():
        o = copy.deepcopy(old[osec])
        o.update(OVERRIDE.get(sec, {}))
        rows.append(
            (
                sec,
                o["st"],
                o["per"],
                o["slug"],
                o["title"],
                o["summary"],
                o["trig"],
                o["wa"],
                o["det"],
                o["impact"],
                o["tags"],
                o["ex"],
            )
        )
    for n in NEW:
        rows.append((*n, {}))
    es0431.R[:] = rows
    es0431.PARTS[:] = PARTS
    es0431.SRC.clear()
    es0431.SRC.update(SRC)
    es0431.PREFIX = PREFIX
    out = es0431.build()
    assert len(out) == 73 == len({r["id"] for r in out}), len(out)
    head = """# STM32G474xx errata from ST ES0430 Rev 10 (2026-11-02).
# Summaries are our own words; read the cited section before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# ES0430 also covers STM32G471xx, STM32G473xx, STM32G483xx and STM32G484xx;
# their peripheral sets differ (HRTIM, FMC, QUADSPI), so this file names only
# STM32G474xx, the part on the roadmap.
# Affected revisions and workaround status come from Table 3 (columns Z, Y
# and X); the sheet has no documentation errata table.
# Where ES0430 and ES0431 describe the same erratum, the summary written for
# ES0431 was reused after reading both sections; each record cites ES0430.
"""
    with open("data/st/stm32g4/errata-es0430.yaml", "w") as f:
        f.write(head)
        yaml.safe_dump(
            dict(schema_version="0.2", kind="errata", records=out),
            f,
            sort_keys=False,
            allow_unicode=True,
            width=100,
        )
    print(len(out))


if __name__ == "__main__":
    main()
