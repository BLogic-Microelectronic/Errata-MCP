# MSPM0G3507 (rev D): SPI0 controller, 1 MHz, even parity per frame, DriverLib

## 1. What the errata change about this design

I checked TI's errata sheet for this chip family (SLAZ742 rev H, 2026-08-31, "MSPM0G3x0x, MSPM0G1x0x, MSPM0G3x0x-Q1 Microcontrollers Errata") for silicon revision D. The SPI module has 8 known errata, and **all of them affect revisions B, C and D; none is fixed in D**. The ones that shape this program:

| Erratum | What the errata sheet says | What it means for this code |
|---|---|---|
| **SPI_ERR_01** (ti-mspm0g-spi-spi-err-01) | "The SPI parity modes controlled by PTEN and PREN in CTL1 are not functional." Workaround: "Do not enable hardware parity (PTEN or PREN in SPI CTL1); compute and check parity in software if needed." | **This is the big one.** The obvious approach, `.parity = DL_SPI_PARITY_EVEN` in `DL_SPI_Config`, does **not work** on this chip. The code keeps `DL_SPI_PARITY_NONE` and does parity entirely in software. |
| **SPI_ERR_02** (ti-mspm0g-spi-spi-err-02) | "After a wake-up from a low-power state, the first few clocks and data bits of the first byte sent are not propagated, so that byte can be corrupted." Workaround: "Disable the SPI module. Enter the low-power mode with WFI. After waking up (from any source), enable the SPI module again." | The 1-second wait is a **busy-wait**, not WFI sleep, so the SPI never sees a low-power wake-up. Section 4 shows what to add if you later want to sleep. |
| **CPU_ERR_03** (ti-mspm0g-cache-cpu-err-03) | "A prefetch still pending when the device enters a low-power mode can fetch all zeros; if the wake-up path does not overwrite the prefetcher and cache, corrupted instructions can run." | Another reason not to use WFI for a simple 1 s delay. If you do sleep, this needs a workaround too (section 4). |
| **SPI_ERR_03** (ti-mspm0g-spi-spi-err-03) and **SPI_ERR_07** (ti-mspm0g-spi-spi-err-07) | ERR_03: "With CSCLR enabled in peripheral mode and SPH = 0, an SCK glitch shifts the received data right". ERR_07: "In peripheral mode with SPH = 0, a TX FIFO write at the same moment as a controller read request can suppress the underflow event." | Both hit the **peripheral** (the other end of the bus) when SPH = 0. I pick **SPI mode 1 (CPOL = 0, CPHA/SPH = 1)** so that, if the other end is also an MSPM0, it is not exposed to either. The parity check also catches many of these corruptions, which matches TI's own suggestion to check each frame. |
| **SPI_ERR_04** (ti-mspm0g-spi-spi-err-04) | "In peripheral receive-only mode with SPI_PHASE = 1, the IDLE interrupt and BUSY status toggle after each frame". Workaround: "configure it for transmit and receive." | Only matters for the peripheral side. Since we use PHASE = 1, the other MSPM0 (if any) must run in transmit-and-receive mode, not receive-only. |
| **SPI_ERR_05 / ERR_10** | RX-timeout in peripheral mode and DMA-on-RTOUT problems. | Not triggered: this code is controller-side, polled, no RX timeout, no DMA. |
| **SPI_ERR_06** (ti-mspm0g-spi-spi-err-06) | "During a debug halt, IDLE/BUSY only gates the FIFO strobes, so BUSY can set while data the controller sends is never latched". | The code never relies on BUSY to decide that data arrived; it waits for the RX FIFO instead. Don't trust results captured while halted at a breakpoint mid-transfer. |

Other errata touched by the helper peripherals used for reporting:

| Erratum | Quote | Handling |
|---|---|---|
| **IOMUX_ERR_02** (ti-mspm0g-gpio-iomux-err-02) | "reading the PINCM registers with a faster CPU clock can return corrupted values. Writes are not affected." (fast = above 40 MHz) | The CPU runs at 32 MHz (SYSOSC), and the code only **writes** IOMUX registers. |
| **UART_ERR_02** (ti-mspm0g-usart-uart-err-02) | "The EOT interrupt does not fire when CTL0.TXE = 1 and CTL0.RXE = 0." Workaround: "Set both TXE and RXE; the RX pin does not need to be assigned." | The report UART is configured `DL_UART_MAIN_DIRECTION_TX_RX` although only TX is used. |
| **UART_ERR_11 / ERR_07** | Receive-timeout problems. | RX timeout is not used. |
| **UART_ERR_01/04, SYSOSC_ERR_0x** | All about STANDBY/STOP low-power modes or FCL. | Not used: no low-power mode, FCL left disabled. |

## 2. How the software parity works

**Parity bit**: one extra bit sent with each data word. With **even parity** the parity bit is chosen so that the total number of `1` bits (8 data bits + parity bit) is even. That makes the parity bit simply the XOR of the 8 data bits. If one bit (or any odd number of bits) flips on the wire, the count becomes odd and the receiver sees the mismatch.

Hardware parity on MSPM0 would append the parity bit to the frame as a 9th bit. Since that hardware is broken (SPI_ERR_01), the code builds the **same on-wire format in software**: the SPI is set to **9-bit frames** (`DL_SPI_DATA_SIZE_9`), MSB first:

```
bit:   8   7   6   5   4   3   2   1   0
      D7  D6  D5  D4  D3  D2  D1  D0   P      P = D7 ^ D6 ^ ... ^ D0  (even parity)
```

So each 8-bit data frame still goes out as one SPI transaction with its parity bit right behind it. The receiver takes the incoming 9-bit word, splits off bit 0, recomputes the parity of bits 8..1, and flags an error if they differ.

**The other end of the bus must use the same format**: 9-bit frames, SPI mode 1 (clock idle low, data sampled on the falling edge… specifically CPHA = 1: data changes on the first edge, sampled on the second), MSB first, and its own transmit words built with the same even-parity rule. If it is also an MSPM0, it must also leave PTEN/PREN off and do this in software (same erratum).

Limitations, stated honestly: one parity bit detects any **odd** number of flipped bits per frame, but **not** an even number (two flips cancel). Also a line stuck low gives `0x000`, which has valid even parity. If you need stronger protection, add a CRC over the 16-byte block on top (TI's workaround text for SPI_ERR_03/07 also suggests a CRC).

## 3. Complete `main.c`

Assumptions (edit the marked block if your board differs):

* Clock: default **SYSOSC 32 MHz**, MCLK = ULPCLK = BUSCLK = 32 MHz.
* SPI bit rate: `SPI clock / ((1 + SCR) * 2)` → `32 MHz / ((1 + 15) * 2) = 1 MHz`, so `SCR = 15`.
* Reports go out on **UART0, 115200 baud, 8N1** on PA10 (TX) / PA11 (RX), which is the XDS110 back-channel UART on the LP-MSPM0G3507 LaunchPad. Divisor: `32 MHz / (16 * 115200) = 17.361` → integer 17, fraction `round(0.361 * 64) = 23`.
* LED1 on PA0 (active-low on the LaunchPad) lights after any parity error.
* **SPI0 pin mapping**: I could not verify the SPI0 IOMUX pin choices here, so they sit in one block at the top. Confirm the `IOMUX_PINCMxx` index and `..._PF_SPI0_...` function name for each pin in SysConfig or the datasheet pin table for your package before building.

```c
/*
 * main.c - MSPM0G3507 (silicon rev D), TI MSPM0 DriverLib
 *
 * SPI0 controller, 1 MHz, 8 data bits per frame protected by an even
 * parity bit, computed and checked in SOFTWARE.
 * A 16-byte buffer is sent once per second; every byte clocked back in on
 * POCI is parity-checked and errors are reported on UART0 and LED1.
 *
 * Errata reference: SLAZ742 rev H (2026-08-31),
 * "MSPM0G3x0x, MSPM0G1x0x, MSPM0G3x0x-Q1 Microcontrollers Errata".
 */

#include <stdint.h>
#include <stdbool.h>
#include <ti/devices/msp/msp.h>
#include <ti/driverlib/driverlib.h>

/* ------------------------------------------------------------------------ */
/* Board / pin configuration - VERIFY against SysConfig or the datasheet    */
/* pin table for your package before building.                              */
/* ------------------------------------------------------------------------ */
#define SPI_INST                 SPI0

#define SPI_SCLK_IOMUX           (IOMUX_PINCM34)               /* PA12 */
#define SPI_SCLK_FUNC            (IOMUX_PINCM34_PF_SPI0_SCLK)
#define SPI_PICO_IOMUX           (IOMUX_PINCM36)               /* PA14 */
#define SPI_PICO_FUNC            (IOMUX_PINCM36_PF_SPI0_PICO)
#define SPI_POCI_IOMUX           (IOMUX_PINCM35)               /* PA13 */
#define SPI_POCI_FUNC            (IOMUX_PINCM35_PF_SPI0_POCI)
#define SPI_CS0_IOMUX            (IOMUX_PINCM19)               /* PA8  */
#define SPI_CS0_FUNC             (IOMUX_PINCM19_PF_SPI0_CS0)

#define UART_INST                UART0
#define UART_TX_IOMUX            (IOMUX_PINCM21)               /* PA10 */
#define UART_TX_FUNC             (IOMUX_PINCM21_PF_UART0_TX)
#define UART_RX_IOMUX            (IOMUX_PINCM22)               /* PA11 */
#define UART_RX_FUNC             (IOMUX_PINCM22_PF_UART0_RX)

#define LED_PORT                 GPIOA
#define LED_PIN                  DL_GPIO_PIN_0                 /* PA0, active low */
#define LED_IOMUX                (IOMUX_PINCM1)

/* ------------------------------------------------------------------------ */
/* Timing                                                                   */
/* ------------------------------------------------------------------------ */
#define CPU_CLK_HZ               32000000UL  /* SYSOSC base frequency       */
#define SPI_SCR_1MHZ             15U         /* 32 MHz / ((1+15)*2) = 1 MHz */
#define UART_IBRD_115200         17U         /* 32e6/(16*115200) = 17.361   */
#define UART_FBRD_115200         23U         /* round(0.361 * 64) = 23      */
#define POWER_STARTUP_DELAY      16U

#define BUF_LEN                  16U

/* ------------------------------------------------------------------------ */
/* Peripheral configurations                                                */
/* ------------------------------------------------------------------------ */
static const DL_SPI_ClockConfig gSpiClockConfig = {
    .clockSel    = DL_SPI_CLOCK_BUSCLK,          /* 32 MHz */
    .divideRatio = DL_SPI_CLOCK_DIVIDE_RATIO_1,
};

static const DL_SPI_Config gSpiConfig = {
    .mode          = DL_SPI_MODE_CONTROLLER,
    /*
     * SPI mode 1: CPOL = 0, CPHA (SPH) = 1.
     * SPH = 1 keeps an MSPM0 peripheral on the other end clear of
     * ti-mspm0g-spi-spi-err-03 (SLAZ742 rev H, SPI_ERR_03) and
     * ti-mspm0g-spi-spi-err-07 (SLAZ742 rev H, SPI_ERR_07), which both
     * require SPH = 0 in peripheral mode.
     */
    .frameFormat   = DL_SPI_FRAME_FORMAT_MOTO4_POL0_PHA1,
    /*
     * Workaround for ti-mspm0g-spi-spi-err-01 (SLAZ742 rev H, SPI_ERR_01):
     * hardware parity (PTEN/PREN) does not work on rev B/C/D, so it stays
     * OFF and parity is done in software below.
     */
    .parity        = DL_SPI_PARITY_NONE,
    /*
     * 9-bit frames = 8 data bits + 1 software parity bit, i.e. the same
     * on-wire format hardware parity would have produced.
     */
    .dataSize      = DL_SPI_DATA_SIZE_9,
    .bitOrder      = DL_SPI_BIT_ORDER_MSB_FIRST,
    .chipSelectPin = DL_SPI_CHIP_SELECT_0,
};

static const DL_UART_Main_ClockConfig gUartClockConfig = {
    .clockSel    = DL_UART_MAIN_CLOCK_BUSCLK,
    .divideRatio = DL_UART_MAIN_CLOCK_DIVIDE_RATIO_1,
};

static const DL_UART_Main_Config gUartConfig = {
    .mode        = DL_UART_MAIN_MODE_NORMAL,
    /*
     * Workaround for ti-mspm0g-usart-uart-err-02 (SLAZ742 rev H, UART_ERR_02):
     * enable RX together with TX so end-of-transmission works, even though
     * only TX is used for reporting.
     */
    .direction   = DL_UART_MAIN_DIRECTION_TX_RX,
    .flowControl = DL_UART_MAIN_FLOW_CONTROL_NONE,
    .parity      = DL_UART_MAIN_PARITY_NONE,
    .wordLength  = DL_UART_MAIN_WORD_LENGTH_8_BITS,
    .stopBits    = DL_UART_MAIN_STOP_BITS_ONE,
};

/* ------------------------------------------------------------------------ */
/* State                                                                    */
/* ------------------------------------------------------------------------ */
static uint8_t           gTxBuf[BUF_LEN];
static uint8_t           gRxBuf[BUF_LEN];
static volatile uint32_t gParityErrorsTotal = 0;
static volatile uint32_t gBlocksSent        = 0;

/* ------------------------------------------------------------------------ */
/* Software even parity                                                     */
/* ------------------------------------------------------------------------ */

/* Returns 1 if 'b' has an odd number of 1 bits, else 0.
 * For even parity this is exactly the parity bit to append. */
static inline uint16_t even_parity_bit(uint8_t b)
{
    b ^= (uint8_t)(b >> 4);
    b ^= (uint8_t)(b >> 2);
    b ^= (uint8_t)(b >> 1);
    return (uint16_t)(b & 1U);
}

/* 8 data bits -> 9-bit SPI word: [8:1] = data, [0] = even parity bit. */
static inline uint16_t spi_frame_encode(uint8_t data)
{
    return (uint16_t)(((uint16_t)data << 1) | even_parity_bit(data));
}

/* 9-bit SPI word -> data byte. Returns true if parity is correct. */
static inline bool spi_frame_decode(uint16_t word, uint8_t *data)
{
    uint8_t  d = (uint8_t)((word >> 1) & 0xFFU);
    uint16_t p = (uint16_t)(word & 1U);
    *data = d;
    return (even_parity_bit(d) == p);
}

/* ------------------------------------------------------------------------ */
/* Minimal UART text output (no printf needed)                              */
/* ------------------------------------------------------------------------ */
static void uart_putc(char c)
{
    DL_UART_Main_transmitDataBlocking(UART_INST, (uint8_t)c);
}

static void uart_puts(const char *s)
{
    while (*s != '\0') {
        uart_putc(*s++);
    }
}

static void uart_puthex(uint32_t v, uint8_t digits)
{
    static const char hex[] = "0123456789ABCDEF";
    while (digits-- > 0U) {
        uart_putc(hex[(v >> (4U * digits)) & 0xFU]);
    }
}

static void uart_putdec(uint32_t v)
{
    char     buf[11];
    uint32_t i = 0;
    do {
        buf[i++] = (char)('0' + (v % 10U));
        v /= 10U;
    } while (v != 0U);
    while (i > 0U) {
        uart_putc(buf[--i]);
    }
}

static void report_parity_error(uint32_t block, uint32_t index, uint16_t rawWord)
{
    uart_puts("PARITY ERROR block ");
    uart_putdec(block);
    uart_puts(" byte ");
    uart_putdec(index);
    uart_puts(" raw9=0x");
    uart_puthex(rawWord, 3);
    uart_puts(" data=0x");
    uart_puthex((rawWord >> 1) & 0xFFU, 2);
    uart_puts(" pbit=");
    uart_putc((rawWord & 1U) ? '1' : '0');
    uart_puts("\r\n");

    DL_GPIO_clearPins(LED_PORT, LED_PIN);   /* LED on (active low) */
}

/* ------------------------------------------------------------------------ */
/* Init                                                                     */
/* ------------------------------------------------------------------------ */
static void sysctl_init(void)
{
    DL_SYSCTL_setBORThreshold(DL_SYSCTL_BOR_THRESHOLD_LEVEL_0);
    /* 32 MHz SYSOSC as MCLK. Staying at 32 MHz (<= 40 MHz) also keeps us
     * clear of ti-mspm0g-gpio-iomux-err-02 (SLAZ742 rev H, IOMUX_ERR_02);
     * in addition this code only writes IOMUX registers, never reads them. */
    DL_SYSCTL_setSYSOSCFreq(DL_SYSCTL_SYSOSC_FREQ_BASE);
    DL_SYSCTL_setMCLKDivider(DL_SYSCTL_MCLK_DIVIDER_DISABLE);
    DL_SYSCTL_setULPCLKDivider(DL_SYSCTL_ULPCLK_DIV_1);
}

static void power_init(void)
{
    DL_GPIO_reset(GPIOA);
    DL_SPI_reset(SPI_INST);
    DL_UART_Main_reset(UART_INST);

    DL_GPIO_enablePower(GPIOA);
    DL_SPI_enablePower(SPI_INST);
    DL_UART_Main_enablePower(UART_INST);

    delay_cycles(POWER_STARTUP_DELAY);
}

static void gpio_init(void)
{
    /* SPI0 */
    DL_GPIO_initPeripheralOutputFunction(SPI_SCLK_IOMUX, SPI_SCLK_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI_PICO_IOMUX, SPI_PICO_FUNC);
    DL_GPIO_initPeripheralInputFunction (SPI_POCI_IOMUX, SPI_POCI_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI_CS0_IOMUX,  SPI_CS0_FUNC);

    /* UART0 */
    DL_GPIO_initPeripheralOutputFunction(UART_TX_IOMUX, UART_TX_FUNC);
    DL_GPIO_initPeripheralInputFunction (UART_RX_IOMUX, UART_RX_FUNC);

    /* LED1 */
    DL_GPIO_initDigitalOutput(LED_IOMUX);
    DL_GPIO_setPins(LED_PORT, LED_PIN);     /* off (active low) */
    DL_GPIO_enableOutput(LED_PORT, LED_PIN);
}

static void spi_init(void)
{
    DL_SPI_setClockConfig(SPI_INST, &gSpiClockConfig);
    DL_SPI_init(SPI_INST, &gSpiConfig);

    /* 32 MHz / ((1 + 15) * 2) = 1 MHz */
    DL_SPI_setBitRateSerialClockDivider(SPI_INST, SPI_SCR_1MHZ);
    DL_SPI_setFIFOThreshold(SPI_INST,
                            DL_SPI_RX_FIFO_LEVEL_1_2_FULL,
                            DL_SPI_TX_FIFO_LEVEL_1_2_EMPTY);

    /* Hardware parity explicitly not enabled - SPI_ERR_01, see gSpiConfig. */
    DL_SPI_enable(SPI_INST);
}

static void uart_init(void)
{
    DL_UART_Main_setClockConfig(UART_INST, &gUartClockConfig);
    DL_UART_Main_init(UART_INST, &gUartConfig);
    DL_UART_Main_setOversampling(UART_INST, DL_UART_OVERSAMPLING_RATE_16X);
    DL_UART_Main_setBaudRateDivisor(UART_INST, UART_IBRD_115200, UART_FBRD_115200);
    /* RX timeout is not used: avoids UART_ERR_07 / UART_ERR_11. */
    DL_UART_Main_enable(UART_INST);
}

/* ------------------------------------------------------------------------ */
/* SPI transfer of one block with per-frame parity                          */
/* ------------------------------------------------------------------------ */

/* Returns number of parity errors in the received block. */
static uint32_t spi_transfer_block(const uint8_t *tx, uint8_t *rx, uint32_t len,
                                   uint32_t blockNo)
{
    uint32_t errors = 0;

    /* Drop anything stale in the RX FIFO so TX and RX words stay paired. */
    while (!DL_SPI_isRXFIFOEmpty(SPI_INST)) {
        (void)DL_SPI_receiveData16(SPI_INST);
    }

    for (uint32_t i = 0; i < len; i++) {
        DL_SPI_transmitDataBlocking16(SPI_INST, spi_frame_encode(tx[i]));

        /*
         * Wait for the received word itself rather than polling BUSY:
         * BUSY/IDLE are unreliable during a debug halt
         * (ti-mspm0g-spi-spi-err-06, SLAZ742 rev H, SPI_ERR_06).
         * In controller mode every transmitted frame clocks in one
         * received frame, so this always completes.
         */
        uint16_t raw = DL_SPI_receiveDataBlocking16(SPI_INST) & 0x1FFU;

        if (!spi_frame_decode(raw, &rx[i])) {
            errors++;
            report_parity_error(blockNo, i, raw);
        }
    }
    return errors;
}

/* ------------------------------------------------------------------------ */
/* main                                                                     */
/* ------------------------------------------------------------------------ */
int main(void)
{
    sysctl_init();
    power_init();
    gpio_init();
    spi_init();
    uart_init();

    for (uint32_t i = 0; i < BUF_LEN; i++) {
        gTxBuf[i] = (uint8_t)i;
    }

    uart_puts("\r\nSPI0 1 MHz, 8 data bits + software even parity (9-bit frames)\r\n");

    while (1) {
        uint32_t errs = spi_transfer_block(gTxBuf, gRxBuf, BUF_LEN, gBlocksSent);

        gParityErrorsTotal += errs;
        if (errs == 0U) {
            DL_GPIO_setPins(LED_PORT, LED_PIN);    /* LED off: block clean */
        }

        uart_puts("block ");
        uart_putdec(gBlocksSent);
        uart_puts(": ");
        uart_putdec(errs);
        uart_puts(" parity error(s), total ");
        uart_putdec(gParityErrorsTotal);
        uart_puts("\r\n");

        gBlocksSent++;
        for (uint32_t i = 0; i < BUF_LEN; i++) {
            gTxBuf[i]++;                           /* change data each block */
        }

        /*
         * 1 s wait as a BUSY-WAIT, deliberately not WFI/sleep:
         *  - ti-mspm0g-spi-spi-err-02 (SLAZ742 rev H, SPI_ERR_02): the first
         *    SPI byte after a low-power wake-up can lose clocks/bits.
         *  - ti-mspm0g-cache-cpu-err-03 (SLAZ742 rev H, CPU_ERR_03): the
         *    prefetcher can fetch bad instructions on low-power entry.
         * Staying in RUN mode avoids both. (Transfer + UART time add a few
         * ms per loop on top of the 1 s.)
         */
        delay_cycles(CPU_CLK_HZ);
    }
}
```

## 4. If you later replace the busy-wait with sleep (WFI)

Then two errata apply and the sleep must be wrapped like this (sketch, to put in place of `delay_cycles(CPU_CLK_HZ)` with a timer interrupt as the wake source):

```c
/* Workaround for ti-mspm0g-spi-spi-err-02 (SLAZ742 rev H, SPI_ERR_02) */
while (DL_SPI_isBusy(SPI_INST)) { }        /* let the last frame finish */
DL_SPI_disable(SPI_INST);

/* Workaround for ti-mspm0g-cache-cpu-err-03 (SLAZ742 rev H, CPU_ERR_03):
 * clear the prefetch enable in CPUSS.CTL and read SHUTDNSTORE0 before WFI,
 * then re-enable the prefetcher after wake-up. */
/* ... disable prefetcher, dummy-read SHUTDNSTORE0 ... */
__WFI();
/* ... re-enable prefetcher ... */

DL_SPI_enable(SPI_INST);                  /* re-enable after ANY wake-up */
```

## 5. Summary

* **Why not just set `DL_SPI_PARITY_EVEN`?** Because on MSPM0G3507 rev D the hardware parity "is not functional" (SPI_ERR_01). The code uses 9-bit SPI frames and puts a software-computed even parity bit in bit 0, which gives the same wire format, and checks every received word the same way.
* **1 MHz** from 32 MHz BUSCLK with `SCR = 15`.
* **Mode 1 (SPH = 1)** so an MSPM0 on the other end avoids SPI_ERR_03 and SPI_ERR_07; that peer must then use transmit-and-receive mode (SPI_ERR_04) and also do software parity.
* **Busy-wait** for the 1 s period, avoiding SPI_ERR_02 and CPU_ERR_03.
* **Parity errors** are reported per byte (block number, byte index, raw 9-bit word) on UART0 and latched on LED1 until a clean block arrives; a running total is kept in `gParityErrorsTotal`.
* **Before building**, verify the SPI0 pin/IOMUX names in the marked block for your package.
