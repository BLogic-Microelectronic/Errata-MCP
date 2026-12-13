"""Draft ES0206 (STM32F427/429) records: ES0182 summaries reused where both
sheets were read side by side (2026-12-13), plus new entries. Writes the data
file; the YAML is the data."""
import copy

import yaml

REVS = ["A", "Y", "1", "3", "4", "5", "B"]
PARTS = ["STM32F427xx", "STM32F429xx"]
SOURCE = dict(
    document_id="ES0206", document_revision="24", date="2026-07-16",
    title="STM32F427/437xx and STM32F429/439xx device errata",
    url="https://www.st.com/resource/en/errata_sheet/es0206-stm32f427437-and-stm32f429439-device-errata-stmicroelectronics.pdf",
)
ST = {"A": "available", "P": "partial", "N": "none"}
# Table 3, columns A Y 1 3 4 5 B ("-" = not applicable)
T = {
 "2.1.1": "AAAAAAA", "2.1.2": "AAAAAAA", "2.1.3": "AAAAAAA",
 **{f"2.2.{i}": "AAAAAAA" for i in range(1, 12)}, "2.2.10": "NNNNNNN",
 "2.2.12": "NN-----", "2.2.13": "NNN----", "2.2.14": "AAA----", "2.2.15": "AAAAAAA",
 "2.3.1": "NNNNNNN", "2.3.2": "AAA----", "2.3.3": "PPP----", "2.3.4": "AAA----",
 "2.3.5": "A------", "2.3.6": "AA-----", "2.3.7": "AAA----", "2.3.8": "AAA----",
 "2.3.9": "AAAAAAA", "2.3.11": "--AAAAA", "2.3.12": "AAAAAAA", "2.3.13": "AAAAAAA",
 "2.3.14": "AAAAAAA", "2.3.15": "AAAAAAA",
 "2.4.1": "NNNNNNN", "2.4.2": "AAAAAAA", "2.4.3": "NNNNNNN", "2.4.4": "AAAAAAA", "2.4.5": "AAAAAAA",
 "2.5.1": "AAAAAAA", "2.6.1": "AAAAAAA", "2.6.2": "NNNNNNN",
 "2.7.1": "PPPPPPP", "2.7.3": "NNNNNNN", "2.7.4": "PPPPPPP",
 **{f"2.8.{i}": "AAAAAAA" for i in range(1, 5)},
 "2.9.1": "NNNNNNN", "2.9.2": "AAAAAAA", "2.9.3": "AAAAAAA", "2.9.4": "AAAAAAA",
 "2.9.5": "NNNNNNN", "2.9.6": "AAAAAAA",
 **{f"2.10.{i}": "AAAAAAA" for i in range(1, 7)},
 "2.11.1": "NNNNNNN", "2.11.2": "AAAAAAA", "2.11.3": "NNNNNNN", "2.11.4": "NNNNNNN",
 "2.11.5": "AAAAAAA", "2.11.6": "NNNNNNN", "2.11.7": "AAAAAAA", "2.11.8": "AAAAAAA", "2.11.9": "AAAAAAA",
 **{f"2.12.{i}": "AAAAAAA" for i in range(1, 7)}, "2.13.1": "NNNNNNN",
 **{f"2.14.{i}": "AAAAAAA" for i in range(1, 7)}, "2.14.2": "NNNNNNN",
 "2.15.1": "AAAAAAA", "2.15.2": "NNNNNNN",
 **{f"2.16.{i}": "AAAAAAA" for i in range(1, 13)},
 "2.16.2": "NNNNNNN", "2.16.3": "PPPPPPP", "2.16.7": "PPPPPPP", "2.16.10": "PPPPPPP",
}
# ES0206 section -> ES0182 section
MAP = {
 "2.1.1": "2.1.1", "2.1.2": "2.1.2", "2.1.3": "2.1.3",
 "2.2.1": "2.2.3", "2.2.2": "2.2.4", "2.2.3": "2.2.5", "2.2.4": "2.2.6", "2.2.5": "2.2.7",
 "2.2.6": "2.2.12", "2.2.7": "2.2.13", "2.2.8": "2.2.15", "2.2.9": "2.2.17",
 "2.2.10": "2.2.18", "2.2.11": "2.2.20",
 "2.3.1": "2.3.1", "2.3.2": "2.3.2", "2.3.6": "2.3.3",
 "2.4.1": "2.4.1", "2.4.2": "2.4.2", "2.4.3": "2.4.4", "2.4.4": "2.4.5", "2.4.5": "2.4.6",
 "2.5.1": "2.5.1", "2.6.1": "2.6.1", "2.6.2": "2.6.2",
 "2.7.1": "2.7.1", "2.7.3": "2.7.3", "2.7.4": "2.7.4",
 **{f"2.8.{i}": f"2.8.{i}" for i in range(1, 5)},
 **{f"2.9.{i}": f"2.9.{i}" for i in range(1, 7)},
 **{f"2.10.{i}": f"2.10.{i}" for i in range(1, 7)},
 **{f"2.11.{i}": f"2.11.{i}" for i in range(1, 10)},
 **{f"2.12.{i}": f"2.12.{i}" for i in range(1, 7)},
 "2.13.1": "2.13.1",
 **{f"2.14.{i}": f"2.14.{i}" for i in range(1, 7)},
 "2.15.1": "2.15.1", "2.15.2": "2.15.2",
 **{f"2.16.{i}": f"2.16.{i}" for i in range(1, 13)},
}
# Where the ES0206 text gives a different workaround or wording than ES0182.
OVERRIDE = {
 "2.2.4": dict(workaround=dict(status="available", summary=
    "Disable all wake-up sources in use, clear their flags, enable them again and only then enter Standby; "
    "a source that is still high then wakes the chip at once with a power reset instead of being missed.")),
 "2.2.9": dict(description_summary=
    "After the DBP bit is written, backup-domain protection is disabled or enabled only after a delay that "
    "depends on the AHB/APB1 prescalers, so immediate accesses can be lost."),
 "2.4.5": dict(workaround=dict(status="available", summary=
    "Avoid that clock ratio: raise the APB2 clock, lower the transfer bandwidth, or lower SDIO_CK.")),
 "2.12.1": dict(workaround=dict(status="available", summary=
    "In master transmit mode disable the SPI only when TXE = 1 and BSY = 0, do not release NSS in the middle "
    "of a slave transfer, and do not rely on BSY in receive-only master mode.")),
 "2.16.6": dict(workaround=dict(status="available", summary=
    "Leave at least four TX_CLK/RX_CLK cycles between writes to the same register; if back-to-back writes are "
    "needed, read the register when they are done and write it again four cycles later.")),
}

def N(sec, per, slug, title, summary, trig, status_wa, det, impact=None, tags=(), parts=None, fixed=None, unverified=None):
    return dict(sec=sec, per=per, slug=slug, title=title, summary=summary, trig=trig, wa=status_wa,
                det=det, impact=impact, tags=list(tags), parts=parts, fixed=fixed, unverified=unverified)

NEW = [
 N("2.2.12", "power", "overdrive-underdrive-unavailable",
   "Over-drive and under-drive modes are not available on early silicon",
   "Over-drive and under-drive power modes cannot be used. The section text names revision A only, while Table 3 also lists revision Y.",
   ["Revision A or Y silicon", "Over-drive (180 MHz operation) or under-drive mode needed"],
   None, "revision_check", "functional", ["over-drive", "under-drive"], unverified=["affected_silicon_revisions"]),
 N("2.2.13", "power", "1v7-limited-temperature",
   "1.7 V operation limited to 0 to 70 °C on early silicon",
   "Revision A and Y parts run from 1.7 V only between 0 and 70 °C; from revision 1 the sheet extends 1.7 V operation to the full temperature range of each suffix. Table 3 lists the limitation for revisions A, Y and 1.",
   ["Revision A, Y or 1 silicon", "Supply below 1.8 V outside 0 to 70 °C"],
   None, "revision_check", "functional", ["1v7", "temperature"], unverified=["affected_silicon_revisions"]),
 N("2.2.14", "flash", "pa12-flash-read-corruption",
   "Flash reads can be corrupted when PA12 is used, on parts using bank 2",
   "With VDD between 2.7 and 3.6 V, using PA12 as a GPIO or alternate function, in input or output, can corrupt data read from flash on 2 MB parts and on 1 MB parts with dual-bank enabled. 512 KB parts and 1 MB parts in single-bank mode are not affected. The sheet says revision 3 fixes it.",
   ["Revision A, Y or 1 silicon", "STM32F42xxI, or STM32F42xxG with dual-bank enabled", "VDD 2.7 to 3.6 V", "PA12 used as GPIO or alternate function"],
   ("available", "Leave PA12 unconnected on the board, configured as push-pull output driven low, use no alternate function on it, and use OTG_HS in full-speed mode instead of OTG_FS."),
   "revision_check", "data_corruption", ["pa12", "dual-bank", "usb"],
   parts=["STM32F427xG", "STM32F427xI", "STM32F429xG", "STM32F429xI"], fixed="3"),
 N("2.2.15", "flash", "dcache-read-while-write",
   "Data cache can be corrupted by read-while-write in dual-bank mode",
   "In dual-bank mode with the data cache on, a flash write to one bank updates the cache; a read from the other bank during that update can corrupt the cache, and later hits return wrong data.",
   ["Dual-bank flash mode", "Data cache enabled (DCEN)", "Writing one bank while reading data from the other"],
   ("available", "Before any flash write, clear DCEN in FLASH_ACR; after it, reset the cache by setting then clearing DCRST and enable it again."),
   "static", "data_corruption", ["dual-bank", "data-cache", "read-while-write"]),
 N("2.3.3", "fsmc", "sdram-read-before-init-hang",
   "Reading an SDRAM bank before initialisation hangs the system",
   "A read from an SDRAM bank before the SDRAM controller has been initialised hangs the system without raising a fault.",
   ["SDRAM bank read before the FMC SDRAM controller is initialised", "Revision A, Y or 1 silicon"],
   ("partial", "Do not access the SDRAM until its initialisation is complete."),
   "documentation_only", "hang_or_reset", ["sdram"]),
 N("2.3.4", "fsmc", "sdram-row-end-burst-interrupted",
   "Interrupted CPU burst read across an SDRAM row returns wrong data",
   "With the SDRAM read FIFO off (RBURST = 0), an interrupt during an 8- or 16-bit CPU burst read of undetermined length (LDM) that crosses SDRAM rows can return wrong data from the next row. 32-bit reads are not affected.",
   ["Revision A, Y or 1 silicon", "RBURST = 0 in FMC_SDCR1", "8- or 16-bit LDM burst crossing an SDRAM row", "Interrupt during the burst"],
   ("available", "Enable the SDRAM read FIFO with RBURST in FMC_SDCR1."),
   "static", "data_corruption", ["sdram"]),
 N("2.3.5", "fsmc", "stack-heap-read-corruption",
   "CPU reads from FMC used as stack or heap can be corrupted",
   "On revision A, an interrupt during a CPU read from external memory used as stack, heap or variables can corrupt the read data or cause a hard fault. Reads by other bus masters are not affected.",
   ["Revision A silicon", "FMC memory used for stack, heap or variables", "Interrupt during a CPU read from the FMC"],
   ("available", "Do not place stack or heap in FMC memory and disable interrupts around CPU reads from it, or read it through DMA."),
   "revision_check", "data_corruption", ["stack", "heap"]),
 N("2.3.7", "fsmc", "sdram-static-bank-switching",
   "SDRAM and static FMC banks cannot be used concurrently",
   "On revisions A, Y and 1 the FMC cannot access a dynamic (SDRAM) bank and a static bank at the same time.",
   ["Revision A, Y or 1 silicon", "SDRAM and NOR/PSRAM or NAND/PC Card banks used together"],
   ("available", "Put the SDRAM in self-refresh before accessing a static bank, and send a Normal mode command before going back to the SDRAM."),
   "documentation_only", "functional", ["sdram", "bank-switching"]),
 N("2.3.8", "fsmc", "nor-psram-write-protocol",
   "NOR/PSRAM write after an interrupted read violates the write protocol",
   "If an interrupted CPU read from a NOR/PSRAM bank is followed by an asynchronous write to a NOR/PSRAM bank, FMC_NWE is released together with FMC_NEx, breaking the memory's write timing. The sheet states that this causes no functional issue.",
   ["Revision A, Y or 1 silicon", "Interrupted CPU read from a NOR/PSRAM bank followed by an asynchronous write"],
   ("none", "The sheet gives no workaround."), "documentation_only", None, ["nor", "psram"],
   unverified=["workaround"]),
 N("2.3.9", "fsmc", "sync-burst-read-corruption-waiten",
   "Synchronous burst read with wait corrupted by an access to a bank without wait",
   "When one static bank is synchronous with WAITEN set and another has WAITEN cleared, a burst read stalled by the memory's wait signal and followed by an access to the bank without wait returns corrupted data.",
   ["Synchronous static bank with WAITEN set", "Another bank with WAITEN cleared in FMC_BCRx", "Wait signal active during the burst read"],
   ("available", "Set WAITEN and the same WAITPOL on all static banks, and enable the internal pull-up on PD6 (FMC_NWAIT)."),
   "static", "data_corruption", ["nwait", "synchronous-memory"]),
 N("2.3.11", "fsmc", "mux-psram-burst-write-missed",
   "Burst write missed after an interrupted read from multiplexed PSRAM",
   "An interrupt during a CPU read from a multiplexed PSRAM bank with burst write disabled (CBURSTRW cleared), followed by a burst write to another bank, makes the burst write get lost.",
   ["Revision 1 or later silicon", "Multiplexed PSRAM bank with CBURSTRW cleared in FMC_BCRx", "Interrupt during a CPU read, then a burst write to another bank"],
   ("available", "Set CBURSTRW on every bank; asynchronous writes then need an AHB access size equal to the memory width."),
   "static", "data_corruption", ["psram", "burst-write"]),
 N("2.3.12", "fsmc", "busturn-bank-switch-hang",
   "Bank switch with different BUSTURN settings can hang the FMC",
   "A single read from a synchronous NOR/PSRAM bank with non-zero BUSTURN, followed by an access to an asynchronous multiplexed bank with BUSTURN = 0, hangs the system when the CLKDIV ratio is four HCLK periods or more.",
   ["Synchronous bank with BUSTURN > 0", "Asynchronous multiplexed bank with BUSTURN = 0", "CLKDIV of at least four HCLK periods"],
   ("available", "Give every NOR/PSRAM bank in use a non-zero BUSTURN."),
   "static", "hang_or_reset", ["busturn"]),
 N("2.3.13", "fsmc", "nand-busy-wrong-data",
   "Wrong data read from a NAND that is still busy",
   "If R/B (on NWAIT) goes active as chip select is released after a read command, the NAND controller can miss it and sample wrong data when MEMSET is 0x00 or ATTHOLD is 0x00 or 0x01.",
   ["NAND flash with R/B connected to NWAIT", "MEMSET = 0x00, or ATTHOLD = 0x00 or 0x01"],
   ("available", "Set MEMSET above 0x00 or ATTHOLD above 0x01."),
   "static", "data_corruption", ["nand"]),
 N("2.3.14", "fsmc", "continuous-clock-stops",
   "FMC_CLK can stop with continuous clock and divide-by-2",
   "With the continuous clock enabled and FMC_CLK at HCLK/2, a byte access to a 32-bit bank can stop the clock; for static memories a synchronous access, or an asynchronous access other than a byte access on the 32-bit bus, restarts it.",
   ["Continuous clock enabled (CCLKEN)", "FMC_CLK divided by 2", "Byte access to a 32-bit bank"],
   ("available", "With the continuous clock on, do not use divide-by-2 when 32-bit asynchronous memories get byte accesses."),
   "static", "hang_or_reset", ["continuous-clock"]),
 N("2.3.15", "fsmc", "sdram-bank-address-corruption",
   "Interrupted SDRAM burst read can return wrong data from another bank",
   "With the SDRAM read FIFO on (RBURST set), an interrupt during an LDM burst from one SDRAM internal bank followed by a CPU read from another internal bank returns wrong data when that address is already in the read FIFO.",
   ["RBURST set in FMC_SDCR1", "Interrupted CPU LDM burst from one SDRAM bank", "Next CPU read from another internal bank at an address held in the FIFO"],
   ("available", "Disable the read FIFO, or send PRECHARGE ALL before the second read, or do a dummy write before switching banks."),
   "static", "data_corruption", ["sdram"]),
]


def main():
    old = {r["source"]["section"]: r for r in
           yaml.safe_load(open("data/st/stm32f4/errata-es0182.yaml"))["records"]}
    out = []

    def revs(sec):
        return [rv for rv, s in zip(REVS, T[sec]) if s != "-"]

    def status(sec):
        st = {s for s in T[sec] if s != "-"}
        assert len(st) == 1, sec
        return ST[st.pop()]

    for sec, osec in MAP.items():
        r = copy.deepcopy(old[osec])
        slug = r["id"].split("-", 3)[3]
        if sec.startswith(("2.14.", "2.15.")):  # keep usbotgfs/usbotghs apart
            slug = r["id"].split("-", 2)[2]
        r["id"] = f"st-stm32f4-427-{slug}"
        r["part_numbers"] = PARTS
        r["affected_silicon_revisions"] = revs(sec)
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
        r = {"id": f"st-stm32f4-427-{n['per']}-{n['slug']}", "vendor": "st", "family": "stm32f4",
             "part_numbers": n["parts"] or PARTS, "affected_silicon_revisions": revs(sec),
             "fixed_in_revision": n["fixed"], "peripheral": n["per"], "title": n["title"],
             "description_summary": n["summary"], "trigger_conditions": n["trig"]}
        if n["impact"]:
            r["impact"] = n["impact"]
        w = {"status": status(sec)}
        if n["wa"]:
            w["summary"] = n["wa"][1]
        r["workaround"] = w
        r["detectability"] = n["det"]
        r["source"] = {**SOURCE, "section": sec}
        r["tags"] = n["tags"]
        if n["unverified"]:
            r["unverified_fields"] = n["unverified"]
        out.append(r)
    out.sort(key=lambda r: tuple(int(x) for x in r["source"]["section"].split(".")))
    assert len(out) == 95 == len(T), (len(out), len(T))
    head = """# STM32F427xx/STM32F429xx errata from ST ES0206 Rev 24 (2026-07-16).
# Summaries are our own words; read the cited section before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# ES0206 also covers STM32F437xx/STM32F439xx; like the ES0182 data, this file
# names only the parts on the roadmap.
# Affected revisions and workaround status come from Table 3 (columns A, Y,
# 1, 3, 4, 5, B). The documentation errata in Table 4 (2.2.16, 2.3.10, 2.7.2)
# have no record.
# Where ES0206 and ES0182 describe the same erratum, the summary written for
# ES0182 was reused after reading both sections; each record cites ES0206.
"""
    body = yaml.safe_dump({"schema_version": "0.2", "kind": "errata", "records": out},
                          sort_keys=False, width=100, allow_unicode=True)
    open("data/st/stm32f4/errata-es0206.yaml", "w").write(head + body)
    print(len(out), "records")


main()
