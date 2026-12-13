# MSPM0G3507 (rev D): SPI0 controller, 1 MHz, even parity checked in software

## Errata that shape this design

I looked these up in TI's errata sheet SLAZ742 rev H (2026-08-31). All of them affect silicon revision D and none is fixed in any revision.

| Erratum | What goes wrong | What this code does about it |
|---|---|---|
| **SPI_ERR_01**: SPI hardware parity does not work | The SPI parity modes controlled by `PTEN` and `PREN` in `CTL1` do not work. | **This is the main one.** Hardware parity is left off (`DL_SPI_PARITY_NONE`, so `PTEN`/`PREN` stay 0). The parity bit is calculated and checked **in software**. |
| **SPI_ERR_02**: the first SPI clocks are lost after wake-up from low power | The first byte sent after a low-power wake-up can be corrupted. | The 1 s wait is a busy-wait, so the CPU never runs `WFI`. If you later add sleep, disable SPI0 before `WFI` and enable it again after wake-up. The code has a comment at that spot. |
| **CPU_ERR_03**: the prefetcher can fetch wrong instructions on low-power entry | Corrupted instructions can run after wake-up. | This is avoided for the same reason (no low-power entry). If you add `WFI`, also disable the prefetcher and read `SHUTDNSTORE0` before it, then re-enable the prefetcher after wake-up. |
| **SPI_ERR_03 / SPI_ERR_07**: in **peripheral** mode with `SPH = 0`, received data can be shifted and underflow events missed | These hit the device on the *other* end if it is also an MSPM0. | The bus uses `SPH = 1` (Motorola 4-wire, `SPO = 0`, `SPH = 1`). The peer has to use the same mode. If the peer is an MSPM0 in peripheral mode, that keeps it clear of both errata. The parity check also catches a shifted frame in most cases. |
| **SPI_ERR_06**: IDLE/BUSY are wrong while the debugger halts the core | `BUSY` can't be trusted during a debug halt. | The code never uses `BUSY` to decide that a burst is finished. It counts the frames it has received, one received frame for each frame sent. |
| **SPI_ERR_10**: DMA on the RX timeout trigger misses bytes | The DMA transfer count goes wrong. | No DMA is used. The FIFOs are polled. |
| **IOMUX_ERR_02**: IOMUX register reads can be wrong above 40 MHz | `PINCM` reads can return corrupted values. | MCLK stays at SYSOSC 32 MHz, and the code only writes IOMUX registers. |
| **UART_ERR_02**: the end-of-transmission (EOT) interrupt doesn't fire when only TX is enabled | Only matters if the EOT interrupt is used. | The report UART is polled, but both TX and RX are enabled anyway (`DL_UART_MAIN_DIRECTION_TX_RX`). |
| SYSOSC_ERR_01/02/04/05/06 | Clock problems with FCL (frequency-correction loop) mode. | FCL stays off (the reset default), and SYSPLL isn't used. |

## How parity is carried on the wire

Because the hardware parity block is broken (SPI_ERR_01), the parity bit is sent as part of the SPI frame itself.

- **Even parity:** the parity bit is chosen so that the total number of `1` bits (8 data bits + parity bit) is even. A single flipped bit, or any odd number of flipped bits, makes the count odd, so the receiver can detect it.
- **Frame format:** SPI0 runs with a **9-bit data size**. Each frame is still one 8-bit payload byte, plus its parity bit as the last bit clocked out:

  ```
  bit:   8  7  6  5  4  3  2  1 | 0
         D7 D6 D5 D4 D3 D2 D1 D0 | P    (MSB first, P = even parity over D7..D0)
  ```

  So each frame protects itself, as hardware parity would have done. The peer device must use the same format: 9-bit frames, MSB first, mode `SPO=0/SPH=1`, 1 MHz. It checks parity the same way, and it adds a parity bit to every byte it sends back.
- **Receiver check:** count the `1` bits in all 9 received bits. If the count is odd, the frame was corrupted. Every received frame is checked, and each error is printed on UART0 with the frame index, the raw 9-bit value and the data byte.

## Clock and bit-rate math

- After reset, MCLK = BUSCLK = SYSOSC = 32 MHz. SPI0 is clocked from BUSCLK with a divide ratio of 1.
- In controller mode, the MSPM0 SPI bit rate is `f_SPI / (2 × (1 + SCR))`, where `SCR` is the serial clock divider. 32 MHz / (2 × (1 + 15)) = **1 MHz**, so `SCR = 15`.
- One 9-bit frame takes 9 µs, so a 16-frame burst takes about 150 µs.

## Pins (LP-MSPM0G3507 LaunchPad, check against your board)

| Signal | Pin | IOMUX |
|---|---|---|
| SPI0 SCLK | PA12 | `IOMUX_PINCM34` |
| SPI0 POCI (controller in) | PA13 | `IOMUX_PINCM35` |
| SPI0 PICO (controller out) | PA14 | `IOMUX_PINCM36` |
| SPI0 CS0 | PA8 | `IOMUX_PINCM19` |
| UART0 TX (report, XDS110 back-channel) | PA10 | `IOMUX_PINCM21` |
| UART0 RX | PA11 | `IOMUX_PINCM22` |

The pin choices are collected in one `#define` block at the top of the file. If your board routes SPI0 differently, change them there, using the pin-function table in the MSPM0G3507 datasheet or SysConfig. POCI has a pull-up. If no peripheral is connected, every frame reads back as `0x1FF`, which has nine `1` bits and so fails parity. A missing peer therefore shows up as parity errors instead of reading as silent "valid" zeros.

Build with the MSPM0 SDK, defining `__MSPM0G3507__`, and link the DriverLib library. The file doesn't depend on SysConfig.

## main.c

```c
/*
 * main.c — MSPM0G3507 (silicon rev D), TI MSPM0 DriverLib
 *
 * SPI0 controller, 1 MHz, Motorola 4-wire (SPO=0, SPH=1), MSB first.
 * Every payload byte is sent as a 9-bit frame: 8 data bits + 1 even-parity
 * bit computed in software. Every received frame is parity-checked in software.
 * A 16-byte buffer is sent once per second; parity errors on received bytes
 * are reported on UART0 (115200 8N1).
 *
 * Errata references: SLAZ742 rev H (2026-08-31),
 * "MSPM0G3x0x, MSPM0G1x0x, MSPM0G3x0x-Q1 Microcontrollers Errata".
 */

#include <stdint.h>
#include <stdbool.h>
#include <ti/devices/msp/msp.h>
#include <ti/driverlib/driverlib.h>

/* ------------------------------------------------------------------------ */
/* Clocks                                                                   */
/* ------------------------------------------------------------------------ */
#define CPUCLK_FREQ_HZ          (32000000UL)   /* SYSOSC base freq, MCLK = BUSCLK */
#define POWER_STARTUP_DELAY     (16U)          /* cycles after enabling peripheral power */

/* SPI bit rate = BUSCLK / (2 * (1 + SCR)) = 32 MHz / (2 * 16) = 1 MHz */
#define SPI0_SCR_FOR_1MHZ       (15U)

/* ------------------------------------------------------------------------ */
/* Pins (LP-MSPM0G3507) — check against the datasheet pin-function table    */
/* ------------------------------------------------------------------------ */
#define SPI0_SCLK_IOMUX         (IOMUX_PINCM34)              /* PA12 */
#define SPI0_SCLK_FUNC          (IOMUX_PINCM34_PF_SPI0_SCLK)
#define SPI0_POCI_IOMUX         (IOMUX_PINCM35)              /* PA13 */
#define SPI0_POCI_FUNC          (IOMUX_PINCM35_PF_SPI0_POCI)
#define SPI0_PICO_IOMUX         (IOMUX_PINCM36)              /* PA14 */
#define SPI0_PICO_FUNC          (IOMUX_PINCM36_PF_SPI0_PICO)
#define SPI0_CS0_IOMUX          (IOMUX_PINCM19)              /* PA8  */
#define SPI0_CS0_FUNC           (IOMUX_PINCM19_PF_SPI0_CS0)

#define UART0_TX_IOMUX          (IOMUX_PINCM21)              /* PA10 */
#define UART0_TX_FUNC           (IOMUX_PINCM21_PF_UART0_TX)
#define UART0_RX_IOMUX          (IOMUX_PINCM22)              /* PA11 */
#define UART0_RX_FUNC           (IOMUX_PINCM22_PF_UART0_RX)

/* ------------------------------------------------------------------------ */
/* Application                                                              */
/* ------------------------------------------------------------------------ */
#define TX_LEN                  (16U)
#define SPI_FIFO_DEPTH          (4U)
#define FRAME_MASK              (0x01FFU)      /* 9-bit frame */

static uint8_t  gTxBuf[TX_LEN];
static uint8_t  gRxData[TX_LEN];
static uint16_t gRxFrame[TX_LEN];

static uint32_t gBurstCount        = 0U;
static uint32_t gTotalParityErrors = 0U;

/* ======================================================================== */
/* Parity helpers                                                           */
/* ======================================================================== */

/*
 * Returns the even-parity bit for an 8-bit value: 1 if the byte has an odd
 * number of 1 bits (so that data + parity has an even count), else 0.
 * XOR-folding: after the three steps bit 0 holds the XOR of all 8 bits.
 */
static inline uint16_t even_parity_bit(uint8_t b)
{
    b ^= (uint8_t)(b >> 4);
    b ^= (uint8_t)(b >> 2);
    b ^= (uint8_t)(b >> 1);
    return (uint16_t)(b & 1U);
}

/* Build a 9-bit frame: D7..D0 in bits 8..1, even-parity bit in bit 0. */
static inline uint16_t make_frame(uint8_t data)
{
    return (uint16_t)(((uint16_t)data << 1) | even_parity_bit(data));
}

/* Returns true if the 9-bit frame has even parity (i.e. no detected error). */
static inline bool frame_parity_ok(uint16_t frame)
{
    uint8_t  data = (uint8_t)((frame >> 1) & 0xFFU);
    uint16_t p    = (uint16_t)(frame & 1U);
    return (p == even_parity_bit(data));
}

/* ======================================================================== */
/* UART0 report output (polled)                                             */
/* ======================================================================== */

static void uart_putc(char c)
{
    DL_UART_Main_transmitDataBlocking(UART0, (uint8_t)c);
}

static void uart_puts(const char *s)
{
    while (*s != '\0') {
        if (*s == '\n') {
            uart_putc('\r');
        }
        uart_putc(*s++);
    }
}

static void uart_puthex(uint32_t v, uint32_t digits)
{
    static const char hex[] = "0123456789ABCDEF";
    while (digits-- > 0U) {
        uart_putc(hex[(v >> (digits * 4U)) & 0xFU]);
    }
}

static void uart_putdec(uint32_t v)
{
    char buf[10];
    uint32_t i = 0U;
    do {
        buf[i++] = (char)('0' + (v % 10U));
        v /= 10U;
    } while ((v != 0U) && (i < sizeof(buf)));
    while (i > 0U) {
        uart_putc(buf[--i]);
    }
}

/* ======================================================================== */
/* Initialisation                                                           */
/* ======================================================================== */

static void sysctl_init(void)
{
    /*
     * MCLK = BUSCLK = SYSOSC at its 32 MHz base frequency, no SYSPLL, no HFXT.
     * Keeping MCLK <= 40 MHz avoids IOMUX_ERR_02 (SLAZ742 rev H, IOMUX_ERR_02);
     * this code only ever writes IOMUX registers anyway.
     * SYSOSC FCL is left at its reset default (off), which keeps this design
     * out of the FCL-related SYSOSC_ERR_01/02/04/05/06 conditions.
     */
    DL_SYSCTL_setBORThreshold(DL_SYSCTL_BOR_THRESHOLD_LEVEL_0);
    DL_SYSCTL_setSYSOSCFreq(DL_SYSCTL_SYSOSC_FREQ_BASE);
    DL_SYSCTL_setMCLKDivider(DL_SYSCTL_MCLK_DIVIDER_DISABLE);
    DL_SYSCTL_disableHFXT();
    DL_SYSCTL_disableSYSPLL();
}

static void power_init(void)
{
    DL_GPIO_reset(GPIOA);
    DL_SPI_reset(SPI0);
    DL_UART_Main_reset(UART0);

    DL_GPIO_enablePower(GPIOA);
    DL_SPI_enablePower(SPI0);
    DL_UART_Main_enablePower(UART0);
    delay_cycles(POWER_STARTUP_DELAY);
}

static void gpio_init(void)
{
    /* SPI0 */
    DL_GPIO_initPeripheralOutputFunction(SPI0_SCLK_IOMUX, SPI0_SCLK_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI0_PICO_IOMUX, SPI0_PICO_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI0_CS0_IOMUX,  SPI0_CS0_FUNC);
    /*
     * POCI with pull-up: with no peripheral attached every frame reads 0x1FF
     * (nine 1 bits -> odd -> parity error), so a missing or dead peer is
     * reported instead of silently reading as valid zero bytes.
     */
    DL_GPIO_initPeripheralInputFunctionFeatures(SPI0_POCI_IOMUX, SPI0_POCI_FUNC,
        DL_GPIO_INVERSION_DISABLE, DL_GPIO_RESISTOR_PULL_UP,
        DL_GPIO_HYSTERESIS_DISABLE, DL_GPIO_WAKEUP_DISABLE);

    /* UART0 (report) */
    DL_GPIO_initPeripheralOutputFunction(UART0_TX_IOMUX, UART0_TX_FUNC);
    DL_GPIO_initPeripheralInputFunction(UART0_RX_IOMUX, UART0_RX_FUNC);
}

static const DL_SPI_ClockConfig gSpiClockConfig = {
    .clockSel    = DL_SPI_CLOCK_BUSCLK,          /* 32 MHz */
    .divideRatio = DL_SPI_CLOCK_DIVIDE_RATIO_1,
};

static const DL_SPI_Config gSpiConfig = {
    .mode          = DL_SPI_MODE_CONTROLLER,
    /*
     * SPO = 0, SPH = 1. SPH = 1 keeps an MSPM0 peer in peripheral mode out of
     * the SPH = 0 conditions of SPI_ERR_03 (CSCLR right-shift of RX data) and
     * SPI_ERR_07 (missed TX underflow) — SLAZ742 rev H, SPI_ERR_03 / SPI_ERR_07.
     */
    .frameFormat   = DL_SPI_FRAME_FORMAT_MOTO4_POL0_PHA1,
    /*
     * Workaround for ti-mspm0g-spi-spi-err-01 (SLAZ742 rev H, SPI_ERR_01):
     * SPI hardware parity (CTL1.PTEN / CTL1.PREN) does not work on rev B/C/D.
     * Leave it disabled; parity is generated and checked in software instead,
     * carried as bit 0 of a 9-bit frame (8 data bits + 1 parity bit).
     */
    .parity        = DL_SPI_PARITY_NONE,
    .dataSize      = DL_SPI_DATA_SIZE_9,
    .bitOrder      = DL_SPI_BIT_ORDER_MSB_FIRST,
    .chipSelectPin = DL_SPI_CHIP_SELECT_0,
};

static void spi0_init(void)
{
    DL_SPI_setClockConfig(SPI0, (DL_SPI_ClockConfig *)&gSpiClockConfig);
    DL_SPI_init(SPI0, (DL_SPI_Config *)&gSpiConfig);
    DL_SPI_setBitRateSerialClockDivider(SPI0, SPI0_SCR_FOR_1MHZ);   /* 1 MHz */
    DL_SPI_setFIFOThreshold(SPI0, DL_SPI_RX_FIFO_LEVEL_1_2_FULL,
                                  DL_SPI_TX_FIFO_LEVEL_1_2_EMPTY);
    /* No DMA is used, so SPI_ERR_10 (DMA on RX-timeout trigger) cannot occur. */
    DL_SPI_enable(SPI0);
}

static const DL_UART_Main_ClockConfig gUartClockConfig = {
    .clockSel    = DL_UART_MAIN_CLOCK_BUSCLK,
    .divideRatio = DL_UART_MAIN_CLOCK_DIVIDE_RATIO_1,
};

static const DL_UART_Main_Config gUartConfig = {
    .mode        = DL_UART_MAIN_MODE_NORMAL,
    /*
     * TX and RX both enabled. Only polled TX is used, but with TXE=1/RXE=0 the
     * EOT interrupt would not fire (SLAZ742 rev H, UART_ERR_02), so keep both.
     */
    .direction   = DL_UART_MAIN_DIRECTION_TX_RX,
    .flowControl = DL_UART_MAIN_FLOW_CONTROL_NONE,
    .parity      = DL_UART_MAIN_PARITY_NONE,
    .wordLength  = DL_UART_MAIN_WORD_LENGTH_8_BITS,
    .stopBits    = DL_UART_MAIN_STOP_BITS_ONE,
};

static void uart0_init(void)
{
    DL_UART_Main_setClockConfig(UART0, (DL_UART_Main_ClockConfig *)&gUartClockConfig);
    DL_UART_Main_init(UART0, (DL_UART_Main_Config *)&gUartConfig);
    /* 115200 baud from 32 MHz, 16x oversampling: 32e6/(16*115200) = 17.36 -> IBRD 17, FBRD 23 */
    DL_UART_Main_setOversampling(UART0, DL_UART_OVERSAMPLING_RATE_16X);
    DL_UART_Main_setBaudRateDivisor(UART0, 17U, 23U);
    DL_UART_Main_enable(UART0);
}

/* ======================================================================== */
/* SPI transfer with software parity                                        */
/* ======================================================================== */

/*
 * Full-duplex transfer of `len` bytes. Each byte goes out as a 9-bit frame with
 * its even-parity bit; each received frame is stored raw and parity-checked.
 * Returns the number of received frames that failed the parity check.
 *
 * Completion is decided by counting received frames (one RX frame per TX frame
 * in controller mode), not by the BUSY flag, which is not reliable while the
 * debugger halts the core (SLAZ742 rev H, SPI_ERR_06).
 */
static uint32_t spi0_transfer_with_parity(const uint8_t *tx, uint8_t *rxData,
                                          uint16_t *rxFrame, uint32_t len)
{
    uint32_t txIdx = 0U;
    uint32_t rxIdx = 0U;
    uint32_t errors = 0U;

    /* Drop any stale frames left in the RX FIFO. */
    while (!DL_SPI_isRXFIFOEmpty(SPI0)) {
        (void)DL_SPI_receiveData16(SPI0);
    }

    while (rxIdx < len) {
        /*
         * Keep at most SPI_FIFO_DEPTH frames in flight so the 4-entry RX FIFO
         * can never overflow.
         */
        if ((txIdx < len) && ((txIdx - rxIdx) < SPI_FIFO_DEPTH) &&
            !DL_SPI_isTXFIFOFull(SPI0)) {
            DL_SPI_transmitData16(SPI0, make_frame(tx[txIdx]));
            txIdx++;
        }

        if (!DL_SPI_isRXFIFOEmpty(SPI0)) {
            uint16_t f = (uint16_t)(DL_SPI_receiveData16(SPI0) & FRAME_MASK);
            rxFrame[rxIdx] = f;
            rxData[rxIdx]  = (uint8_t)((f >> 1) & 0xFFU);
            if (!frame_parity_ok(f)) {
                errors++;
            }
            rxIdx++;
        }
    }
    return errors;
}

static void report_burst(uint32_t errors)
{
    uint32_t i;

    uart_puts("burst ");
    uart_putdec(gBurstCount);
    if (errors == 0U) {
        uart_puts(": 16 bytes OK\n");
        return;
    }

    uart_puts(": ");
    uart_putdec(errors);
    uart_puts(" PARITY ERROR(S)\n");
    for (i = 0U; i < TX_LEN; i++) {
        if (!frame_parity_ok(gRxFrame[i])) {
            uart_puts("  rx[");
            uart_putdec(i);
            uart_puts("] frame=0x");
            uart_puthex(gRxFrame[i], 3U);
            uart_puts(" data=0x");
            uart_puthex(gRxData[i], 2U);
            uart_puts(" parity=");
            uart_putc((char)('0' + (gRxFrame[i] & 1U)));
            uart_puts("\n");
        }
    }
    uart_puts("  total parity errors so far: ");
    uart_putdec(gTotalParityErrors);
    uart_puts("\n");
}

/* ======================================================================== */
/* main                                                                     */
/* ======================================================================== */

int main(void)
{
    uint32_t i;

    sysctl_init();
    power_init();
    gpio_init();
    spi0_init();
    uart0_init();

    for (i = 0U; i < TX_LEN; i++) {
        gTxBuf[i] = (uint8_t)i;
    }

    uart_puts("\nMSPM0G3507 SPI0 1 MHz, 8 data + 1 even-parity bit (software)\n");

    while (1) {
        uint32_t errors = spi0_transfer_with_parity(gTxBuf, gRxData, gRxFrame, TX_LEN);
        gBurstCount++;
        gTotalParityErrors += errors;
        report_burst(errors);

        /* Change the payload a little each burst so successive frames differ. */
        for (i = 0U; i < TX_LEN; i++) {
            gTxBuf[i] = (uint8_t)(gTxBuf[i] + 1U);
        }

        /*
         * 1 s period by busy-waiting: the CPU never enters a low-power mode, so
         * SPI_ERR_02 (first SPI clocks lost after wake-up) and CPU_ERR_03
         * (prefetcher fetches bad instructions on low-power entry) cannot occur
         * (SLAZ742 rev H, SPI_ERR_02 / CPU_ERR_03).
         *
         * If you replace this with a timer + WFI to save power, you must:
         *   - DL_SPI_disable(SPI0) before WFI and DL_SPI_enable(SPI0) after
         *     wake-up (workaround for ti-mspm0g-spi-spi-err-02), and
         *   - disable the flash prefetcher (CPUSS.CTL) and read SHUTDNSTORE0
         *     before WFI, then re-enable the prefetcher after wake-up
         *     (workaround for ti-mspm0g-cache-cpu-err-03).
         * The burst plus the UART report takes only a few ms, which is small
         * next to the 1 s wait.
         */
        delay_cycles(CPUCLK_FREQ_HZ);
    }
}
```

## Notes and limits

- **What parity can and cannot detect:** one parity bit detects any *odd* number of flipped bits in a frame. It misses an even number of flips (for example 2 bits). If you need stronger protection, add a CRC over the whole 16-byte block on top of this. TI's errata sheet suggests a CRC for SPI_ERR_03 and SPI_ERR_07.
- **If the peer must keep plain 8-bit frames:** a 9-bit frame is the closest software match to the broken hardware parity feature, but it needs a peer that can handle 9-bit frames. If the peer can't, keep `DL_SPI_DATA_SIZE_8` and send a separate parity (or CRC) byte. The `make_frame` / `frame_parity_ok` helpers would then move from per-frame to per-message.
- **The 1 s timing:** the period comes from SYSOSC, whose accuracy is about ±1–2 % without FCL. If you need a precise 1 Hz tick, use a timer. See the low-power comment in `main()` if that timer wakes the CPU from `WFI`.
- Pin and IOMUX names follow the LP-MSPM0G3507 LaunchPad. Check them against your board's schematic before you build.
