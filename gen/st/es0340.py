"""Draft writer for data/st/stm32f1/errata-es0340.yaml (ES0340 Rev 17).

Reuses the ES096 summaries for sections whose ES0340 text was read and found
to match (2026-12-13); the rest are written below from ES0340 itself.
"""
import sys

sys.path.insert(0, "gen/st")
import es096  # noqa: E402

A, P, N = "available", "partial", "none"
REVS = ["Z", "1", "Y", "2", "3", "X"]
PARTS = ["STM32F103xC", "STM32F103xD", "STM32F103xE"]
SRC = dict(
    document_id="ES0340",
    document_revision="17",
    date="2022-06-28",
    title="STM32F101xC/D/E, STM32F103xC/D/E device errata",
    url="https://www.st.com/resource/en/errata_sheet/es0340-stm32f101xcde-stm32f103xcde-device-errata-stmicroelectronics.pdf",
)
# ES096 section -> ES0340 section
MAP = {
    **{f"2.1.{i}": f"2.1.{i}" for i in range(1, 7)},
    **{f"2.2.{i}": f"2.2.{i}" for i in range(1, 9)},
    "2.2.10": "2.2.9", "2.2.11": "2.2.10", "2.2.12": "2.2.12",
    **{f"2.3.{i}": f"2.3.{i}" for i in range(1, 6)},
    "2.3.9": "2.3.13", "2.4.1": "2.4.1", "2.5.1": "2.6.1",
    **{f"2.6.{i}": f"2.7.{i}" for i in (1, 3, 4, 5, 6, 7)},
    **{f"2.7.{i}": f"2.8.{i}" for i in (1, 2, 3)},
    **{f"2.8.{i}": f"2.9.{i}" for i in range(1, 8)},
    **{f"2.9.{i}": f"2.10.{i}" for i in range(1, 7)},
    "2.10.1": "2.11.2", "2.10.2": "2.11.4", "2.11.1": "2.14.1",
    **{f"2.12.{i}": f"2.15.{i}" for i in range(1, 5)},
}

NEW = [
 ("2.2.11","pc3-not-bonded-wlcsp64","gpio",A,
  "Unbonded PC3 in WLCSP64 floats and raises low-power current",
  "In the WLCSP64 package PC3 is not connected to a ball. It resets as a floating input, which draws extra current in low-power modes unless software drives it.",
  ["WLCSP64 package", "PC3 left in its reset state (floating input)", "Low-power modes used"],
  "Configure PC3 as a push-pull output and write 0 to it.", [], "static",
  dict(impact="performance", tags=["wlcsp64","low-power"])),
 ("2.3.6","sdio-d1-conflicts-tim8-ch4","gpio",A,
  "TIM8_CH4 output clashes with SDIO_D1",
  "With the SDIO in 1-bit or 4-bit mode, a TIM8_CH4 output conflicts with SDIO_D1.",
  ["SDIO in 1-bit or 4-bit mode", "TIM8_CH4 configured as an output"],
  "Do not use TIM8_CH4 as an output while the SDIO is in use.", [], "static",
  dict(impact="functional", tags=["pin-conflict","sdio","timer"])),
 ("2.3.7","sdio-d1-conflicts-tim3-remap","gpio",A,
  "Remapped TIM3_CH4 output clashes with SDIO_D1",
  "With the SDIO in 1-bit or 4-bit mode and the TIM3 channels remapped to PC6 to PC9 as outputs, TIM3_CH4 conflicts with SDIO_D1.",
  ["SDIO in 1-bit or 4-bit mode", "TIM3 channels remapped to PC6-PC9 and used as outputs"],
  "Do not use TIM3_CH4 as an output while the SDIO is in use.", [], "static",
  dict(impact="functional", tags=["pin-conflict","sdio","timer"])),
 ("2.3.8","sdio-d2-conflicts-usart3-uart4-tx","gpio",A,
  "Remapped USART3_TX and UART4_TX clash with SDIO_D2",
  "With the SDIO in 1-bit mode, a remapped USART3_TX and UART4_TX each conflict with SDIO_D2.",
  ["SDIO in 1-bit mode", "USART3_TX remapped, or UART4_TX used"],
  "While the SDIO is in use, keep USART3_TX on PB10 or remap it to PD8, and do not use UART4_TX.", [], "static",
  dict(impact="functional", tags=["pin-conflict","sdio","usart"])),
 ("2.3.9","fsmc-nadv-conflicts-i2c1-tim4-ch2","gpio",A,
  "FSMC NADV clashes with I2C1 SDA and TIM4_CH2",
  "When the FSMC is used, its NADV signal is driven high by default once the pin is an alternate-function output, and it conflicts with I2C1 SDA and with a TIM4_CH2 output.",
  ["FSMC in use", "I2C1 on its default pins, or TIM4_CH2 used as an output"],
  "Do not use TIM4_CH2 as an output with the FSMC; for I2C1 use the PB8/PB9 remap, or turn off the FSMC clock in RCC_AHBENR before using I2C1.", [], "static",
  dict(impact="functional", tags=["pin-conflict","fsmc","i2c","timer"])),
 ("2.3.10","fsmc-conflicts-usart2-remap","gpio",A,
  "Remapped USART2 pins clash with FSMC control signals",
  "With the FSMC in use and PD4, PD5 and PD7 as alternate-function outputs, remapped USART2_RTS, USART2_TX and USART2_CK conflict with FSMC_NOE, FSMC_NWE and FSMC_NE1/NCE2.",
  ["FSMC in use", "USART2 remapped to PD4, PD5 and PD7"],
  "Keep USART2 on its default pins.", [], "static",
  dict(impact="functional", tags=["pin-conflict","fsmc","usart"])),
 ("2.3.11","fsmc-8bit-conflicts-usart3-tim1-remap","gpio",A,
  "Remapped USART3 and TIM1 outputs clash with unused FSMC data lines",
  "With the FSMC in 8-bit mode, its unused data lines D8 to D15 still conflict with alternate-function outputs on the same pins: remapped USART3_TX and USART3_CK on PD8 and PD10, and remapped TIM1_CH2, CH3N, CH3 and CH4 on PE11 to PE14.",
  ["FSMC in 8-bit mode", "USART3 fully remapped, or TIM1 channels remapped to PE11-PE14 as outputs"],
  "Use the USART3 default or partial remap, and do not use the remapped TIM1_CH2, CH3N, CH3 or CH4 outputs on PE11 to PE14.", [], "static",
  dict(impact="functional", tags=["pin-conflict","fsmc","usart","timer"])),
 ("2.3.12","i2s2-ws-conflicts-usart3-ck","gpio",A,
  "Earlier use of I2S2 leaves I2S2_WS clashing with USART3_CK",
  "If I2S2 was used and its clock then disabled, I2S2_WS still conflicts with USART3_CK on PB12 when USART3 runs in synchronous mode with PB12 as an alternate-function output.",
  ["I2S2 used earlier, then its clock disabled", "USART3 clocked in synchronous mode with PB12 as alternate-function output"],
  "After disabling the I2S2 clock, reset SPI2 (I2S2) through its software reset.", [], "static",
  dict(impact="functional", tags=["pin-conflict","i2s","usart"])),
 ("2.5.1","multimaster-access","fsmc",A,
  "Two bus masters on the FSMC region at once can fault",
  "Simultaneous accesses to the FSMC address range 0x6000 0000 to 0xA000 0FFF by two masters (DMA1, DMA2 or the CPU) can cause a bus fault or a DMA transfer error.",
  ["Two of DMA1, DMA2 and the CPU access the FSMC memory map at the same time"],
  "Arrange the software so that only one master accesses the FSMC region at a time.", [], "documentation_only",
  dict(impact="hang_or_reset", tags=["dma","bus-fault"])),
 ("2.5.2","dummy-reads-synchronous-burst","fsmc",N,
  "Extra dummy reads at the end of synchronous burst reads",
  "A burst read from a synchronous memory ends with extra reads, as many as the AHB data size needs (two 16-bit reads for a 32-bit access to a 16-bit memory). The values are discarded, so nothing fails functionally.",
  ["Burst reads from a synchronous memory through the FSMC", "Memory where an extra read has side effects (e.g. a FIFO)"],
  None, [], "documentation_only", dict(impact="performance", tags=["synchronous-memory"])),
 ("2.5.3","extra-clock-write-clkdiv1","fsmc",N,
  "One extra clock cycle after synchronous writes with CLKDIV = 1",
  "With CLKDIV = 1 in FSMC_BTRx, each write burst to a synchronous memory is followed by one extra clock cycle after nWE goes inactive; no data is written in that cycle.",
  ["Synchronous memory writes", "CLKDIV = 1 in FSMC_BTRx"],
  None, [], "static", dict(impact="performance", tags=["synchronous-memory"])),
 ("2.11.1","i2s3-slave-ws-ck-timing","spi",N,
  "I2S3 slave can start one bit early in Philips or PCM mode",
  "In I2S Philips or PCM slave mode, if I2S3_WS changes too close to the active I2S3_CK edge, the slave starts too early: data shift by one bit, or the first left and right samples are lost and the rest shift.",
  ["SPI3 used as I2S slave", "I2S Philips or PCM standard"],
  "None; the sheet advises using I2S3 as a slave only in MSB- or LSB-justified mode.", [], "static",
  dict(impact="data_corruption", tags=["i2s","slave"])),
 ("2.11.3","spi2-i2s2-slave-tx-rx","spi",A,
  "SPI2/I2S2 slave can lose data or report false CRC errors",
  "In slave mode on revision Z, TXE can rise twice before RXNE so transmit data is lost, a correct frame can be flagged with CRCERR when receiving with CRC, and the CRC may not be sent after CRCNEXT or at DMA end of transfer.",
  ["Revision Z silicon", "SPI2/I2S2 in slave mode"],
  "Transmit or full duplex only without CRC, without DMA, and with the master stopping the clock after each transfer; in receive-only mode with CRC, on CRCERR read SPI_RXCRC and treat 0 as success.", [], "revision_check",
  dict(revs=["Z"], impact="data_corruption", tags=["slave","crc","i2s"])),
 ("2.12.1","ws-pcm-long-16-to-32","i2s",A,
  "I2S master generates WS every 16 bits in 16-in-32 PCM long mode",
  "As master in PCM long-frame synchronisation with 16-bit data extended to 32 bits, the I2S toggles WS every 16 bits instead of every 32.",
  ["I2S master", "PCM standard with long frame synchronisation", "16-bit data extended to 32-bit frames"],
  "Use plain 16-bit mode without extension when PCM long synchronisation is needed as master.", [], "static",
  dict(impact="functional", tags=["pcm"])),
 ("2.12.2","slave-enable-ws-level","i2s",A,
  "I2S slave enabled at the wrong WS level stays out of sync",
  "If an I2S slave is enabled while the master is already clocking and WS is low (I2S standard) or high (MSB/LSB-justified), the slave starts at once and stays desynchronised.",
  ["I2S slave enabled while the master clock runs", "WS at the active level at enable time"],
  "Enable the slave only while the master holds WS high for the I2S standard, or low for MSB/LSB-justified.", [], "documentation_only",
  dict(impact="data_corruption", tags=["slave"])),
 ("2.12.3","slave-desync-on-glitch","i2s",A,
  "I2S slave silently loses sync after a glitch on SCK or WS",
  "A glitch on SCK or WS can put master and slave out of step, and the slave reports no error.",
  ["I2S slave mode", "Noise or glitches on SCK or WS"],
  "Watch WS with an external interrupt and/or SCK with an input-capture interrupt; on a desynchronisation, disable and re-enable the I2S.", [], "documentation_only",
  dict(impact="data_corruption", tags=["slave"])),
 ("2.13.1","cmd53-power-of-two-only","sdio",A,
  "SDIO CMD53 byte mode only moves power-of-two byte counts",
  "A CMD53 byte-mode transfer can only move 1, 2, 4 and so on up to 512 bytes, so an arbitrary byte count cannot be read in one command.",
  ["SDIO card access with CMD53 byte mode", "Transfer size that is not a power of two"],
  "If the card supports block mode, set the block size to 1 byte and read N bytes with a multiblock CMD53.", [], "documentation_only",
  dict(impact="functional", tags=["cmd53"])),
 ("2.13.2","hw-flow-control-data-errors","sdio",N,
  "SDIO hardware flow control can corrupt written data",
  "With hardware flow control on (bit 14 of SDIO_CLKCR), glitches on SDIO_CK can corrupt data written to the card, which shows as a data CRC failure (DCRCFAIL in SDIO_STA).",
  ["Hardware flow control enabled (HWFC_EN, bit 14 of SDIO_CLKCR)"],
  "None; do not use hardware flow control and handle receive overrun and transmit underrun in software.", [], "static",
  dict(impact="data_corruption", tags=["flow-control"])),
 ("2.13.3","ccrcfail-on-cmd5","sdio",A,
  "SDIO flags CCRCFAIL on the CRC-less CMD5 response",
  "The response to IO_SEND_OP_COND (CMD5) has no CRC, but the controller checks one anyway and sets CCRCFAIL in SDIO_STA.",
  ["CMD5 (IO_SEND_OP_COND) sent to an SDIO card"],
  "Ignore CCRCFAIL for the CMD5 response and clear it with CCRCFAILC in SDIO_ICR.", [], "static",
  dict(impact="cosmetic", tags=["cmd5"])),
 ("2.13.4","negedge-data-corruption","sdio",N,
  "SDIO NEGEDGE mode can read invalid data and responses",
  "With NEGEDGE set, the controller can read invalid data and invalid command responses.",
  ["NEGEDGE set in SDIO_CLKCR"],
  "None; keep NEGEDGE cleared.", [], "static",
  dict(impact="data_corruption", tags=["clock"])),
 ("2.13.5","ce-ata-busy-multiple-write","sdio",A,
  "CE-ATA multiple write can corrupt data while the card is busy",
  "After RW_MULTIPLE_REGISTER or RW_MULTIPLE_BLOCK write commands a CE-ATA card can hold D0 low as busy, but the data state machine starts sending as soon as DTEN = 1, DTDIR = 0 and TXFIFOE = 0, so the write fails and the data lines are corrupted.",
  ["CE-ATA card", "RW_MULTIPLE_REGISTER or RW_MULTIPLE_BLOCK write command", "Data path enabled while the card signals busy"],
  "After the write command, poll the ATA status BSY bit with FAST_IO (CMD39) and enable the data state machine only once the card is not busy.", [], "documentation_only",
  dict(impact="data_corruption", tags=["ce-ata"])),
 ("2.13.6","underrun-not-detected","sdio",A,
  "SDIO can send a corrupted block without flagging underrun",
  "In a host-to-card transfer without hardware flow control, an underrun can go undetected and a bad block is sent when 3 PCLK2 periods plus 3 SDIOCLK periods are at least (32 / bus width) SDIO_CK periods.",
  ["Host-to-card transfer", "Hardware flow control disabled", "3 x T(PCLK2) + 3 x T(SDIOCLK) >= (32 / bus width) x T(SDIO_CK)"],
  "Keep out of that clock ratio: raise the APB2 clock, lower the transfer bandwidth or lower SDIO_CK.", [], "documentation_only",
  dict(impact="data_corruption", tags=["underrun","clock"])),
]

HEAD = """# STM32F103xC/D/E errata from ST ES0340 Rev 17 (2022-06-28).
# Summaries are our own words; read the cited section before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# ES0340 also covers STM32F101xC/D/E, which lacks some peripherals named here
# (USB, CAN, SDIO, I2S); that line is not recorded yet, so part_numbers name
# STM32F103 only.
# Affected revisions come from Table 3 (columns Z, 1, Y, 2, 3, X). The TIM
# and DMA documentation errata (2.4.2, 2.7.2, Table 4) have no record, and
# sections 2.7.8 to 2.7.11, 2.8.4 and 2.8.5 repeat earlier sections word for
# word and are not recorded twice.
# Where ES0340 and ES096 describe the same erratum, the summary written for
# ES096 was reused after reading both sections; each record cites ES0340.
# Workaround status follows Table 3 (A = available, P = partial, N = none).
"""

if __name__ == "__main__":
    rows = []
    for r in es096.R:
        if r[0] not in MAP:
            continue
        ex = dict(r[10])
        ex.pop("revs", None)
        rows.append((MAP[r[0]],) + r[1:10] + (ex,))
    rows += NEW
    rows.sort(key=lambda r: tuple(int(x) for x in r[0].split(".")))
    out = es096.build(rows, REVS, PARTS, SRC, "st-stm32f1-103hd")
    assert len(out) == 76, len(out)
    assert len({r["source"]["section"] for r in out}) == 76
    es096.write("data/st/stm32f1/errata-es0340.yaml", HEAD, out)
    print(len(out))
