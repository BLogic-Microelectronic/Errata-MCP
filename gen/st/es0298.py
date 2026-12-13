"""Draft ES0298 (STM32F446xC/xE) records: ES0182 summaries reused where both
sheets were read side by side (2026-12-13), the D-cache and FMC items written
for ES0206, plus new entries. Writes the data file; the YAML is the data."""

import copy

import yaml

REVS = ["A", "1"]
PARTS = ["STM32F446xC", "STM32F446xE"]
SOURCE = dict(
    document_id="ES0298",
    document_revision="8",
    date="2025-02-25",
    title="STM32F446xC/xE device errata",
    url="https://www.st.com/resource/en/errata_sheet/es0298-stm32f446xcxe-device-errata-stmicroelectronics.pdf",
)
# Table 3: both revision columns (A, 1) carry the same status on every row.
N_ = {
    "2.2.10",
    "2.3.1",
    "2.7.2",
    "2.8.3",
    "2.10.1",
    "2.10.5",
    "2.12.7",
    "2.13.1",
    "2.13.3",
    "2.13.4",
    "2.13.6",
    "2.15.1",
    "2.16.2",
    "2.17.2",
}
P_ = {
    "2.4.4",
    "2.4.5",
    "2.8.1",
    "2.8.4",
    "2.12.2",
    "2.12.4",
    "2.12.5",
    "2.14.3",
    "2.18.1",
}

# ES0298 section -> ES0182 section (titles compared one by one)
MAP = {
    "2.1.1": "2.1.1",
    "2.1.2": "2.1.2",
    "2.1.3": "2.1.3",
    "2.2.1": "2.2.3",
    "2.2.2": "2.2.4",
    "2.2.3": "2.2.5",
    "2.2.4": "2.2.6",
    "2.2.5": "2.2.7",
    "2.2.6": "2.2.12",
    "2.2.7": "2.2.13",
    "2.2.8": "2.2.15",
    "2.2.9": "2.2.17",
    "2.2.10": "2.2.18",
    "2.2.11": "2.2.20",
    "2.3.1": "2.3.1",
    "2.5.1": "2.4.2",
    "2.5.2": "2.4.6",
    "2.6.1": "2.5.1",
    "2.7.1": "2.6.1",
    "2.7.2": "2.6.2",
    "2.8.1": "2.7.1",
    "2.8.3": "2.7.3",
    "2.8.4": "2.7.4",
    **{f"2.9.{i}": f"2.8.{i}" for i in range(1, 5)},
    **{f"2.10.{i}": f"2.9.{i}" for i in range(1, 7)},
    **{f"2.11.{i}": f"2.10.{i}" for i in range(1, 7)},
    **{f"2.13.{i}": f"2.11.{i}" for i in range(1, 10)},
    "2.14.1": "2.12.1",
    "2.14.2": "2.12.2",
    "2.14.4": "2.12.3",
    "2.14.5": "2.12.4",
    "2.14.6": "2.12.5",
    "2.15.1": "2.13.1",
    **{f"2.16.{i}": f"2.14.{i}" for i in range(1, 7)},
    "2.17.1": "2.15.1",
    "2.17.2": "2.15.2",
}
# ES0298 section -> section of the parked ES0206 draft (same text in both sheets)
FROM_206 = {"2.2.12": "2.2.15", "2.3.2": "2.3.13", "2.3.3": "2.3.14"}
OVERRIDE = {
    "2.2.4": dict(
        workaround=dict(
            status="available",
            summary="Disable all wake-up sources in use, clear their flags, enable them again and only then enter Standby; "
            "a source that is still high then wakes the chip at once with a power reset instead of being missed.",
        )
    ),
    "2.2.9": dict(
        description_summary="After the DBP bit is written, backup-domain protection is disabled or enabled only after a delay that "
        "depends on the AHB/APB1 prescalers, so immediate accesses can be lost."
    ),
    "2.5.2": dict(
        workaround=dict(
            status="available",
            summary="Avoid that clock ratio: raise the APB2 clock, lower the transfer bandwidth, or lower SDIO_CK.",
        )
    ),
    # ES0298 names neither the continuous-clock bit nor the divider field.
    "2.2.12": dict(
        description_summary="In dual-bank mode with the data cache on, reading data or code from one flash bank while the other "
        "bank is being written can corrupt the data cache."
    ),
    "2.3.2": dict(
        description_summary="The NAND controller can sample wrong data from a NAND that is still busy when MEMSET is 0x00 or "
        "ATTHOLD is 0x00 or 0x01."
    ),
    "2.3.3": dict(
        title="FSMC_CLK can stop with continuous clock and divide-by-2",
        description_summary="With the continuous clock enabled and FSMC_CLK divided by 2, a byte access to a 32-bit bank can stop "
        "the clock.",
        trigger_conditions=[
            "Continuous clock feature enabled",
            "FSMC_CLK divided by 2",
            "Byte access to a 32-bit bank",
        ],
    ),
}


def N(
    sec, per, slug, title, summary, trig, wa, det, impact=None, tags=(), unverified=None
):
    return dict(
        sec=sec,
        per=per,
        slug=slug,
        title=title,
        summary=summary,
        trig=trig,
        wa=wa,
        det=det,
        impact=impact,
        tags=list(tags),
        unverified=unverified,
    )


NEW = [
    N(
        "2.3.4",
        "fsmc",
        "write-fifo-disabled-read-corruption",
        "Read data can be corrupted when the FSMC write FIFO is disabled",
        "With the write FIFO disabled, a read that arrives while the controller waits for the FIFO to empty, followed by a second read within one FIFO-empty cycle, returns corrupted data.",
        [
            "WFDIS set in FSMC_BCR1 (write FIFO disabled)",
            "Two reads close together while the controller waits for the write FIFO to empty",
        ],
        "Keep the write FIFO enabled.",
        "static",
        "data_corruption",
        ["write-fifo"],
    ),
    N(
        "2.4.1",
        "qspi",
        "qspi-extra-data-end-of-read",
        "QUADSPI writes an extra data item into the FIFO at the end of a read",
        "In indirect read mode with the QUADSPI clock at AHB/2, quad data lines and DDR, a read that coincides with the FIFO becoming full at the end of the transfer puts one extra data item into the FIFO.",
        [
            "Indirect read mode",
            "PRESCALER = 1 in QUADSPI_CR (clock = AHB/2)",
            "DMODE = 0b11 and DDRM = 1 in QUADSPI_CCR",
        ],
        "Read and discard the extra data until BUSY goes low, or set ABORT in QUADSPI_CR after the expected data to flush the FIFO.",
        "static",
        "functional",
        ["quadspi", "ddr"],
    ),
    N(
        "2.4.2",
        "qspi",
        "qspi-first-nibble-lost-after-dummy",
        "QUADSPI loses the first nibble written after a dummy phase",
        "In indirect write mode with at least one dummy cycle, the first nibble of data is not written to the external memory.",
        ["Indirect write mode", "At least one dummy cycle configured"],
        "Replace the dummy phase with alternate bytes of the same length; this works only where the dummy cycles add up to whole bytes on the chosen line count and data rate.",
        "static",
        "data_corruption",
        ["quadspi", "dummy-cycles"],
    ),
    N(
        "2.4.3",
        "qspi",
        "qspi-memory-mapped-wrong-first-read",
        "First memory-mapped QUADSPI read after indirect mode returns wrong data",
        "If memory-mapped mode is entered after an indirect operation that left ADDRESS[1:0] of QUADSPI_AR both set, the first memory-mapped read returns wrong data.",
        [
            "Indirect operation followed by memory-mapped mode",
            "ADDRESS[1:0] = 0b11 in QUADSPI_AR",
        ],
        "Clear QUADSPI_AR before switching to memory-mapped mode (after an indirect read, then abort to clear BUSY), and do not write QUADSPI_DR after clearing it.",
        "static",
        "data_corruption",
        ["quadspi", "memory-mapped"],
    ),
    N(
        "2.4.4",
        "qspi",
        "qspi-memory-mapped-timeout-hang",
        "Memory-mapped QUADSPI reads can fail with the timeout counter enabled",
        "In memory-mapped mode with the timeout counter on, the timeout flag can set on the same clock edge as a new read request, and the QUADSPI can then hang and the read fail.",
        ["Memory-mapped mode", "TCEN set in QUADSPI_CR"],
        "Disable the timeout counter; to release chip select, abort at the end of each memory-mapped read.",
        "static",
        "hang_or_reset",
        ["quadspi", "memory-mapped", "timeout"],
    ),
    N(
        "2.4.5",
        "qspi",
        "qspi-indirect-ar-cleared-by-mapped-access",
        "Memory-mapped access during indirect mode clears QUADSPI_AR",
        "An access to the QUADSPI memory-mapped region while the peripheral runs in indirect mode clears QUADSPI_AR to zero.",
        ["Indirect mode", "Access to the QUADSPI memory-mapped address range"],
        "Avoid such accesses, or write the wanted address to QUADSPI_AR again after each one.",
        "static",
        "functional",
        ["quadspi"],
    ),
    N(
        "2.12.1",
        "i2c",
        "fmpi2c-10bit-header-nack-blocks",
        "FMPI2C cannot start a new transfer after a NACK of the 10-bit address header",
        "In controller mode with 10-bit addressing, if the target does not acknowledge the first address byte, STOP is sent but NACKF and START stay set and no new transfer can be started.",
        [
            "FMPI2C controller mode",
            "10-bit addressing",
            "First address byte not acknowledged",
        ],
        "When NACKF and START are both set, wait for STOPF, clear PE, wait at least three APB cycles and set PE again.",
        "documentation_only",
        "functional",
        ["fmpi2c", "10-bit-address"],
    ),
    N(
        "2.12.2",
        "i2c",
        "fmpi2c-short-setup-time-sampling",
        "FMPI2C samples wrong data when the data setup time is below one kernel clock",
        "If the transmitter's data setup time is shorter than one FMPI2C kernel clock period, the device samples the previous SDA level and can receive a wrong address, data byte or acknowledge.",
        ["FMPI2C kernel clock period longer than the transmitter's data setup time"],
        "Clock the FMPI2C kernel fast enough for the bus mode (the sheet gives at least 4, 10 and 20 MHz for Standard, Fast and Fast-mode Plus), or lengthen the transmitter's setup time.",
        "static",
        "data_corruption",
        ["fmpi2c", "timing"],
    ),
    N(
        "2.12.3",
        "i2c",
        "fmpi2c-spurious-bus-error-controller",
        "FMPI2C can flag a spurious bus error in controller mode",
        "In controller mode the BERR flag can be set, with its interrupt if enabled, although no bus error happened; the transfer itself goes on normally.",
        ["FMPI2C controller mode"],
        "On a bus error interrupt, clear BERR and carry on.",
        "documentation_only",
        None,
        ["fmpi2c"],
    ),
    N(
        "2.12.4",
        "i2c",
        "fmpi2c-reload-last-byte-loss",
        "FMPI2C can lose the last received byte in reload mode",
        "In reception with clock stretching, RELOAD set and NBYTES above 1, if byte N arrives and raises TCR while byte N-1 is still unread, byte N is held back until NBYTES is reloaded, and on instances with an independent kernel clock it can be lost if byte N-1 is read just before the end of byte N.",
        [
            "FMPI2C receiving as controller, or as target with SBC = 1",
            "NOSTRETCH = 0",
            "RELOAD set with NBYTES > 1",
            "Byte N-1 not yet read when byte N completes",
        ],
        "Use reload with NBYTES = 1, split controller receptions above 255 bytes with repeated STARTs instead of reload, or make sure byte N-1 is read (for example by DMA) before TCR is raised.",
        "static",
        "data_corruption",
        ["fmpi2c", "reload"],
    ),
    N(
        "2.12.5",
        "i2c",
        "fmpi2c-spurious-transfer-on-address-match",
        "FMPI2C can start an unintended controller transfer after its own address matches",
        "On a multi-controller bus, if START was set before another controller addressed this device, and FMPI2C_CR2 is not rewritten in time around clearing ADDR, the peripheral still starts a controller transfer once the bus is free, using whatever FMPI2C_CR2 then holds; a late write can leave it in an unpredictable state.",
        [
            "Multi-controller bus",
            "START set before ADDR is set by an own-address match",
            "FMPI2C_CR2 not written, or written less than three kernel clocks before ADDRCF",
        ],
        "With SBC = 0, set ADDRCF and then write FMPI2C_CR2 with START = 0 before the STOP. With SBC = 1, write FMPI2C_CR2 with START = 0, wait more than three kernel clocks, set ADDRCF, then write the same value again before the STOP.",
        "documentation_only",
        "functional",
        ["fmpi2c", "multi-controller"],
    ),
    N(
        "2.12.7",
        "i2c",
        "fmpi2c-ovr-not-set-on-underrun",
        "FMPI2C OVR flag not set on a target transmit underrun",
        "In target transmission without clock stretching, if FMPI2C_TXDR is written in a narrow window around the start of the next byte, 0xFF is sent as on an underrun but OVR is not set.",
        [
            "FMPI2C target transmitter",
            "NOSTRETCH = 1 in FMPI2C_CR1",
            "FMPI2C_TXDR written just as the next byte starts",
        ],
        None,
        "documentation_only",
        "functional",
        ["fmpi2c", "underrun"],
    ),
    N(
        "2.12.8",
        "i2c",
        "fmpi2c-stall-after-first-byte",
        "FMPI2C transmission can stall after the first byte",
        "When the first byte is not preloaded, the first FMPI2C_TXDR write comes less than two kernel clocks after the request, the APB to kernel clock ratio is between 1.5 and 3 and clock stretching is on, the second byte is missed and the peripheral stalls until PE is cleared or it is reset.",
        [
            "First data byte not preloaded in FMPI2C_TXDR",
            "APB clock to kernel clock ratio between 1.5 and 3",
            "NOSTRETCH = 0",
        ],
        "Write the first byte to FMPI2C_TXDR before the transfer starts, or choose clocks with a ratio below 1.5 or above 3.",
        "static",
        "hang_or_reset",
        ["fmpi2c", "clock-ratio"],
    ),
    N(
        "2.12.9",
        "i2c",
        "fmpi2c-sda-held-low-smbus-timeout",
        "FMPI2C target keeps SDA low after an SMBus timeout",
        "If the SMBus timeout expires while the device, as target, is driving SDA low to acknowledge, TIMEOUT is set but SDA is not released, so the bus stays stuck.",
        [
            "FMPI2C target mode with SMBus timeout detection",
            "Timeout expires while the device acknowledges",
        ],
        "On TIMEOUT, wait until the frame should have ended; if STOPF is still clear, clear PE, wait at least three APB cycles and enable the peripheral again.",
        "documentation_only",
        "hang_or_reset",
        ["fmpi2c", "smbus"],
    ),
    N(
        "2.14.3",
        "i2s",
        "i2s-pcm-short-pulse-slave-timing",
        "I2S slave in PCM short-pulse mode is sensitive to WS to CK timing",
        "An I2S slave in PCM short-pulse mode, without asynchronous start, shifts transmitted and received data by one bit and drops two frames instead of one when the master does not meet the WS hold time relative to CK.",
        [
            "I2S slave (I2SCFG = 00 or 01)",
            "PCM standard with short frame sync (I2SSTD = 11, PCMSYNC = 0)",
            "Asynchronous start disabled",
            "Master violates the WS hold time",
        ],
        "Use the legacy (asynchronous start) mode and keep master and slave tightly synchronised.",
        "static",
        "data_corruption",
        ["pcm"],
        unverified=["workaround"],
    ),
    N(
        "2.18.1",
        "cec",
        "cec-tx-blocked-corrupted-start-bit",
        "HDMI-CEC transmission blocks when another device corrupts the start bit",
        "If another device on the line corrupts the transmitted start bit, the transmission is aborted and never retried; no error flag is set and TXSOM stays set, so the transmitter stalls.",
        ["HDMI-CEC transmission", "Start bit corrupted by another device on the line"],
        "Run a software timeout from setting TXSOM (restarted on arbitration loss or reception, stopped on TXBR, TXEND or a TX error); when it expires, restart the CEC peripheral and send again.",
        "documentation_only",
        "hang_or_reset",
        ["hdmi-cec"],
    ),
    N(
        "2.18.2",
        "cec",
        "cec-missed-messages-normal-rx",
        "HDMI-CEC misses its own messages in normal receive mode",
        "In normal receive mode on a multi-node network, messages for other nodes are written into the receive buffer, later messages to this device's address are not acknowledged and RXOVR is set. Listen mode is not affected.",
        [
            "HDMI-CEC normal receive mode",
            "Several nodes on the line, with traffic to other addresses",
        ],
        "Use listen mode (LSTEN) and drop messages addressed to other single listeners.",
        "static",
        "functional",
        ["hdmi-cec"],
    ),
    N(
        "2.18.3",
        "cec",
        "cec-unexpected-txerr",
        "HDMI-CEC can raise TXERR during a transmission because of a slow line",
        "When the output is released, the external pull-up must bring the line to VIH within about two CEC clock cycles; with several unpowered devices loading the line it may not, and TXERR is set unexpectedly.",
        [
            "HDMI-CEC transmission",
            "Heavily loaded line, for example several unpowered devices",
        ],
        "Limit the devices on the line so it rises to VIH within two CEC clock cycles; the sheet gives 111.5 µs as the maximum 10% to 90% rise time.",
        "documentation_only",
        "functional",
        ["hdmi-cec"],
    ),
]


def status(sec):
    return "none" if sec in N_ else "partial" if sec in P_ else "available"


def main():
    old = {
        r["source"]["section"]: r
        for r in yaml.safe_load(open("data/st/stm32f4/errata-es0182.yaml"))["records"]
    }
    parked = {
        r["source"]["section"]: r
        for r in yaml.safe_load(open("gen/st/parked/errata-es0206.yaml"))["records"]
    }
    srcs = [(s, old[o]) for s, o in MAP.items()] + [
        (s, parked[o]) for s, o in FROM_206.items()
    ]
    out = []
    for sec, base in srcs:
        r = copy.deepcopy(base)
        slug = r["id"].split("-", 3)[3]
        if sec.startswith(("2.16.", "2.17.")):  # keep usbotgfs/usbotghs apart
            slug = r["id"].split("-", 2)[2]
        r["id"] = f"st-stm32f4-446-{slug}"
        r["part_numbers"] = PARTS
        r["affected_silicon_revisions"] = REVS
        r["fixed_in_revision"] = None
        for k, v in OVERRIDE.get(sec, {}).items():
            r[k] = v
        r["workaround"]["status"] = status(sec)
        if r["workaround"]["status"] == "none":
            r["workaround"].pop("steps", None)
        r["source"] = {**SOURCE, "section": sec}
        r.pop("unverified_fields", None)
        out.append(r)
    for n in NEW:
        sec = n["sec"]
        r = {
            "id": f"st-stm32f4-446-{n['slug']}",
            "vendor": "st",
            "family": "stm32f4",
            "part_numbers": PARTS,
            "affected_silicon_revisions": REVS,
            "fixed_in_revision": None,
            "peripheral": n["per"],
            "title": n["title"],
            "description_summary": n["summary"],
            "trigger_conditions": n["trig"],
        }
        if n["impact"]:
            r["impact"] = n["impact"]
        w = {"status": status(sec)}
        if n["wa"]:
            w["summary"] = n["wa"]
        r["workaround"] = w
        r["detectability"] = n["det"]
        r["source"] = {**SOURCE, "section": sec}
        r["tags"] = n["tags"]
        if n["unverified"]:
            r["unverified_fields"] = n["unverified"]
        out.append(r)
    out.sort(key=lambda r: tuple(int(x) for x in r["source"]["section"].split(".")))
    ids = [r["id"] for r in out]
    assert len(set(ids)) == len(ids)
    assert len(out) == 83, len(out)
    head = """# STM32F446xC/STM32F446xE errata from ST ES0298 Rev 8 (2025-02-25).
# Summaries are our own words; read the cited section before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# Affected revisions come from the document's summary table (Table 3): every
# limitation applies to revisions A and 1, with the same workaround status in
# both columns. The documentation errata in Table 4 (2.8.2, 2.12.6, 2.12.10)
# have no record.
# Where ES0298 and ES0182 describe the same erratum, the summary written for
# ES0182 was reused after reading both sections; each record cites ES0298.
# The data-cache (2.2.12), NAND (2.3.2) and continuous-clock (2.3.3) summaries
# were first written from ES0206, whose text for them matches ES0298.
# FMPI2C records use the canonical peripheral i2c with the tag fmpi2c.
"""
    body = yaml.safe_dump(
        {"schema_version": "0.2", "kind": "errata", "records": out},
        sort_keys=False,
        width=100,
        allow_unicode=True,
    )
    open("data/st/stm32f4/errata-es0298.yaml", "w").write(head + body)
    print(len(out), "records")


if __name__ == "__main__":
    main()
