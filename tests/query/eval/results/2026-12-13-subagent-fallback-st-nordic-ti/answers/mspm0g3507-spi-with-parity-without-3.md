# MSPM0G3507 (rev D): SPI0 controller at 1 MHz with an even parity bit on every frame

## 1. What the program does

- **SPI0** runs as **controller** (the side that drives the clock, SCLK) at **1 MHz**.
- Each frame carries **8 data bits plus 1 even parity bit**. "Even parity" means the parity bit is chosen so that the 9 transmitted bits always contain an even number of 1s. The receiver counts the 1s again. If the count is odd, at least one bit flipped on the wire, and the frame is reported as corrupted.
- A **16-byte buffer** goes out **once per second**. A SysTick interrupt provides the 1-second timebase.
- Because SPI is full duplex, a frame comes back on POCI for every frame sent on PICO. Every received frame gets its parity checked, and each error is printed on **UART0 at 115200 baud**. On the LaunchPad (LP-MSPM0G3507), UART0 on PA10/PA11 is the XDS110 back-channel, so the output appears on the board's virtual COM port.

## 2. Silicon errata: what this design does about them

Under this task's rules I could not open TI's errata sheet for the MSPM0G350x (no web, no files). So I **cannot quote the exact erratum IDs or wording for revision D**. I won't invent IDs. The design below avoids the SPI behaviours that I remember MSPM0 errata covering, so it stays correct whether or not a given erratum applies to your exact revision. Check the current errata sheet ("MSPM0G350x Microcontrollers Errata", revision column "D") and map each item below to its ID.

| Area | Concern (as I remember it, not verified) | What this code does |
|---|---|---|
| **SPI hardware parity** (`CTL1.PTEN/PREN/PES`, `DL_SPI_setParity()`) | Errata cover the SPI parity logic: the parity bit or the parity-error flag (`PER`) not behaving as the TRM describes. | **Does not use hardware parity.** Parity is computed and checked **in software** and carried as the 9th bit of a 9-bit frame. The wire format is fixed and does not depend on the hardware parity logic. |
| **SPI BUSY status** (`STAT.BUSY`, `DL_SPI_isBusy()`) | Errata cover BUSY not reflecting the true end of a transfer, either clearing early or staying set. | **Never polls BUSY.** A transfer is over when the controller has **received as many frames as it sent**. In full-duplex SPI the last RX frame only lands in the FIFO after its last bit was clocked. A half-SCLK guard delay follows before CS is released. |
| **Hardware chip-select** (CS toggling between frames depends on mode and phase) | CS behaviour between back-to-back frames has caveats. | Uses **3-wire Motorola mode** and drives **CS as a plain GPIO**: low once for the whole 16-frame burst, high afterwards. |
| **Peripheral power-up** | After `enablePower()`, the module needs a few cycles before its registers can be written. | Waits `POWER_STARTUP_DELAY` (16 cycles) after enabling power, as TI's examples do. |
| **RX overflow** | If the CPU falls behind, the 4-entry RX FIFO overflows and frames are lost silently. | The TX side is never allowed more than 4 frames ahead of the RX side. The RX-overflow raw flag is checked and reported anyway. |

## 3. Why the frame is 9 bits on the wire

The question asks for 8-bit frames with a parity bit added. A bit that travels on the wire needs its own clock edge, so a protected 8-bit payload costs **9 SCLK cycles per frame**. On MSPM0 that is set with `DL_SPI_DATA_SIZE_9`. With MSB-first bit order the layout is:

```
bit:   8   7   6   5   4   3   2   1   0
      D7  D6  D5  D4  D3  D2  D1  D0   P      (P = even parity over D7..D0)
```

The receiver therefore sees the data byte first, then the parity bit, exactly what a "byte + parity" link looks like. **The device on the other end must use the same 9-bit framing.** A plain 8-clock SPI peripheral has no room for the parity bit.

## 4. Clock and pin setup

- After reset, MCLK = SYSOSC = **32 MHz**. SPI0 is clocked from BUSCLK (32 MHz, divide ratio 1).
- SPI bit rate = `f_clk / ((1 + SCR) * 2)`, where SCR (serial clock rate) is the divider register. For 1 MHz: 32 MHz / ((1 + 15) * 2) = 1 MHz, so **SCR = 15**.
- Mode: CPOL = 0 (clock idles low) and CPHA = 0 (data sampled on the first, rising edge), i.e. **SPI mode 0**.

**Pins:** the IOMUX numbers below are my best recollection. **Check them against the datasheet pin-attribute table or SysConfig before flashing.** All pin choices sit in one `#define` block so they are easy to change.

| Signal | Pin | IOMUX |
|---|---|---|
| SPI0 SCLK | PA12 | `IOMUX_PINCM34` / `IOMUX_PINCM34_PF_SPI0_SCLK` |
| SPI0 POCI (in) | PA13 | `IOMUX_PINCM35` / `IOMUX_PINCM35_PF_SPI0_POCI` |
| SPI0 PICO (out) | PA14 | `IOMUX_PINCM36` / `IOMUX_PINCM36_PF_SPI0_PICO` |
| CS (GPIO, active low) | PB6 | `IOMUX_PINCM23` |
| UART0 TX | PA10 | `IOMUX_PINCM21` / `IOMUX_PINCM21_PF_UART0_TX` |
| UART0 RX | PA11 | `IOMUX_PINCM22` / `IOMUX_PINCM22_PF_UART0_RX` |

**Bench test without a peripheral:** connect PICO (PA14) to POCI (PA13). Every frame then loops back with correct parity. Set `INJECT_FAULT_EVERY_N` to a non-zero value to flip one bit on purpose and confirm that the checker catches it.

## 5. Complete `main.c`

Build with the MSPM0 SDK. Define `__MSPM0G3507__` for the compiler (the SDK's CCS/IAR/GCC project templates already do this) and link DriverLib.

```c
/*
 * main.c  --  MSPM0G3507 (silicon rev D), TI MSPM0 DriverLib, no SysConfig
 *
 * SPI0 controller, 1 MHz, mode 0, 8-bit payload + 1 software even-parity bit
 * (9-bit SPI frames). Sends a 16-byte buffer once per second, checks parity
 * on every received frame and reports errors over UART0 (115200 8N1).
 *
 * Errata-related design choices (see the accompanying notes):
 *   - SPI hardware parity (CTL1.PTEN/PREN, DL_SPI_setParity) is NOT used;
 *     parity is generated/checked in software.
 *   - SPI BUSY flag is NOT polled; completion = "received N frames".
 *   - Chip select is a GPIO held low for the whole burst (3-wire mode).
 */

#include <stdbool.h>
#include <stdint.h>
#include <ti/driverlib/driverlib.h>

/* ------------------------------------------------------------------------- */
/* Configuration                                                             */
/* ------------------------------------------------------------------------- */

#define CPU_CLK_HZ              (32000000UL)   /* SYSOSC default after reset   */
#define SPI_BITRATE_HZ          (1000000UL)
/* bitrate = CPU_CLK_HZ / ((1 + SCR) * 2)  ->  SCR = 32 MHz / 2 MHz - 1 = 15   */
#define SPI_SCR                 ((CPU_CLK_HZ / (2UL * SPI_BITRATE_HZ)) - 1UL)

#define BUF_LEN                 (16U)
#define SPI_FIFO_DEPTH          (4U)          /* MSPM0 SPI TX/RX FIFO depth     */
#define POWER_STARTUP_DELAY     (16U)         /* cycles after enablePower()     */

/* Half an SCLK period at 1 MHz = 0.5 us = 16 cycles @ 32 MHz; use 2x margin.  */
#define CS_GUARD_CYCLES         (32U)

/* 0 = off. N > 0 = flip D0 of one received frame every N transfers, to prove
 * the checker works in loopback (PICO tied to POCI).                          */
#define INJECT_FAULT_EVERY_N    (0U)

/* ---- Pin mapping: VERIFY against the MSPM0G3507 datasheet / SysConfig ---- */
#define SPI_SCLK_IOMUX          (IOMUX_PINCM34)               /* PA12 */
#define SPI_SCLK_FUNC           (IOMUX_PINCM34_PF_SPI0_SCLK)
#define SPI_POCI_IOMUX          (IOMUX_PINCM35)               /* PA13 */
#define SPI_POCI_FUNC           (IOMUX_PINCM35_PF_SPI0_POCI)
#define SPI_PICO_IOMUX          (IOMUX_PINCM36)               /* PA14 */
#define SPI_PICO_FUNC           (IOMUX_PINCM36_PF_SPI0_PICO)

#define CS_PORT                 (GPIOB)
#define CS_PIN                  (DL_GPIO_PIN_6)
#define CS_IOMUX                (IOMUX_PINCM23)               /* PB6  */

#define UART_TX_IOMUX           (IOMUX_PINCM21)               /* PA10 */
#define UART_TX_FUNC            (IOMUX_PINCM21_PF_UART0_TX)
#define UART_RX_IOMUX           (IOMUX_PINCM22)               /* PA11 */
#define UART_RX_FUNC            (IOMUX_PINCM22_PF_UART0_RX)

/* UART0 sits in PD0 and runs from ULPCLK (= 32 MHz here).
 * 16x oversampling: 32e6 / (16 * 115200) = 17.361 -> IBRD = 17,
 * FBRD = round(0.361 * 64) = 23.                                              */
#define UART_IBRD               (17U)
#define UART_FBRD               (23U)

/* ------------------------------------------------------------------------- */
/* 1-second timebase (SysTick, 1 ms tick)                                    */
/* ------------------------------------------------------------------------- */

static volatile uint32_t g_msTicks   = 0U;
static volatile bool     g_secondDue = false;

void SysTick_Handler(void)
{
    if (++g_msTicks >= 1000U) {
        g_msTicks   = 0U;
        g_secondDue = true;
    }
}

/* ------------------------------------------------------------------------- */
/* Minimal blocking UART output (no printf, keeps the image small)           */
/* ------------------------------------------------------------------------- */

static void uart_putc(char c)
{
    DL_UART_Main_transmitDataBlocking(UART0, (uint8_t) c);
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

static void uart_puthex(uint32_t v, uint8_t digits)
{
    static const char hex[] = "0123456789ABCDEF";
    while (digits-- > 0U) {
        uart_putc(hex[(v >> (4U * digits)) & 0xFU]);
    }
}

static void uart_putdec(uint32_t v)
{
    char buf[10];
    uint8_t i = 0U;
    do {
        buf[i++] = (char) ('0' + (v % 10U));
        v /= 10U;
    } while (v != 0U);
    while (i > 0U) {
        uart_putc(buf[--i]);
    }
}

/* ------------------------------------------------------------------------- */
/* Software even parity                                                      */
/* ------------------------------------------------------------------------- */

/* Returns the XOR of all 8 bits = the even-parity bit (makes the total count
 * of 1s across data + parity even).                                          */
static inline uint8_t even_parity_bit(uint8_t b)
{
    b ^= (uint8_t) (b >> 4);
    b ^= (uint8_t) (b >> 2);
    b ^= (uint8_t) (b >> 1);
    return (uint8_t) (b & 1U);
}

/* 9-bit frame, MSB first on the wire: D7..D0 then P. */
static inline uint16_t frame_encode(uint8_t data)
{
    return (uint16_t) (((uint16_t) data << 1) | even_parity_bit(data));
}

/* Returns true if parity is good; *data gets the payload either way. */
static inline bool frame_decode(uint16_t frame, uint8_t *data)
{
    frame &= 0x1FFU;                           /* 9 valid bits             */
    *data  = (uint8_t) (frame >> 1);
    return (uint8_t) (frame & 1U) == even_parity_bit(*data);
}

/* ------------------------------------------------------------------------- */
/* Hardware initialisation                                                   */
/* ------------------------------------------------------------------------- */

static void power_up(void)
{
    DL_GPIO_reset(GPIOA);
    DL_GPIO_reset(GPIOB);
    DL_SPI_reset(SPI0);
    DL_UART_Main_reset(UART0);

    DL_GPIO_enablePower(GPIOA);
    DL_GPIO_enablePower(GPIOB);
    DL_SPI_enablePower(SPI0);
    DL_UART_Main_enablePower(UART0);

    /* Peripheral registers are not writable until power is stable. */
    DL_Common_delayCycles(POWER_STARTUP_DELAY);
}

static void pins_init(void)
{
    /* SPI0 */
    DL_GPIO_initPeripheralOutputFunction(SPI_SCLK_IOMUX, SPI_SCLK_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI_PICO_IOMUX, SPI_PICO_FUNC);
    DL_GPIO_initPeripheralInputFunction(SPI_POCI_IOMUX, SPI_POCI_FUNC);

    /* Chip select as GPIO, idle high (inactive) before enabling the driver. */
    DL_GPIO_initDigitalOutput(CS_IOMUX);
    DL_GPIO_setPins(CS_PORT, CS_PIN);
    DL_GPIO_enableOutput(CS_PORT, CS_PIN);

    /* UART0 back-channel */
    DL_GPIO_initPeripheralOutputFunction(UART_TX_IOMUX, UART_TX_FUNC);
    DL_GPIO_initPeripheralInputFunction(UART_RX_IOMUX, UART_RX_FUNC);
}

static void spi_init(void)
{
    static const DL_SPI_ClockConfig clk = {
        .clockSel    = DL_SPI_CLOCK_BUSCLK,          /* 32 MHz              */
        .divideRatio = DL_SPI_CLOCK_DIVIDE_RATIO_1,
    };

    static DL_SPI_Config cfg = {
        .mode          = DL_SPI_MODE_CONTROLLER,
        .frameFormat   = DL_SPI_FRAME_FORMAT_MOTO3_POL0_PHA0, /* mode 0, 3-wire */
        .parity        = DL_SPI_PARITY_NONE,  /* HW parity deliberately unused */
        .dataSize      = DL_SPI_DATA_SIZE_9,  /* 8 data + 1 parity bit         */
        .bitOrder      = DL_SPI_BIT_ORDER_MSB_FIRST,
        .chipSelectPin = DL_SPI_CHIP_SELECT_NONE, /* CS driven by GPIO         */
    };

    DL_SPI_setClockConfig(SPI0, (DL_SPI_ClockConfig *) &clk);
    DL_SPI_init(SPI0, &cfg);
    DL_SPI_setBitRateSerialClockDivider(SPI0, SPI_SCR);   /* 1 MHz        */
    DL_SPI_enable(SPI0);
}

static void uart_init(void)
{
    static const DL_UART_Main_ClockConfig clk = {
        .clockSel    = DL_UART_MAIN_CLOCK_BUSCLK,
        .divideRatio = DL_UART_MAIN_CLOCK_DIVIDE_RATIO_1,
    };

    static DL_UART_Main_Config cfg = {
        .mode        = DL_UART_MAIN_MODE_NORMAL,
        .direction   = DL_UART_MAIN_DIRECTION_TX_RX,
        .flowControl = DL_UART_MAIN_FLOW_CONTROL_NONE,
        .parity      = DL_UART_MAIN_PARITY_NONE,
        .wordLength  = DL_UART_MAIN_WORD_LENGTH_8_BITS,
        .stopBits    = DL_UART_MAIN_STOP_BITS_ONE,
    };

    DL_UART_Main_setClockConfig(UART0, (DL_UART_Main_ClockConfig *) &clk);
    DL_UART_Main_init(UART0, &cfg);
    DL_UART_Main_setOversampling(UART0, DL_UART_OVERSAMPLING_RATE_16X);
    DL_UART_Main_setBaudRateDivisor(UART0, UART_IBRD, UART_FBRD);
    DL_UART_Main_enable(UART0);
}

/* ------------------------------------------------------------------------- */
/* SPI burst transfer with parity                                            */
/* ------------------------------------------------------------------------- */

typedef struct {
    uint32_t parityErrors;
    bool     rxOverflow;
} xfer_result_t;

/*
 * Full-duplex transfer of n bytes. Each byte goes out as a 9-bit frame with
 * even parity; each received frame is parity-checked.
 *
 * End of transfer is detected by counting received frames, NOT by the SPI
 * BUSY flag (errata-safe). TX is kept at most SPI_FIFO_DEPTH frames ahead of
 * RX so the 4-entry RX FIFO can never overflow.
 */
static xfer_result_t spi_transfer_parity(const uint8_t *tx, uint8_t *rx,
                                         uint16_t n, uint32_t xferNo)
{
    xfer_result_t res = { 0U, false };
    uint16_t txCount = 0U;
    uint16_t rxCount = 0U;

    (void) xferNo;

    /* Discard anything stale in the RX FIFO and clear the overflow flag. */
    while (!DL_SPI_isRXFIFOEmpty(SPI0)) {
        (void) DL_SPI_receiveData16(SPI0);
    }
    DL_SPI_clearInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW);

    DL_GPIO_clearPins(CS_PORT, CS_PIN);                    /* CS active  */

    while (rxCount < n) {
        /* Push the next frame while staying within the FIFO window. */
        if ((txCount < n) &&
            ((uint16_t) (txCount - rxCount) < SPI_FIFO_DEPTH) &&
            !DL_SPI_isTXFIFOFull(SPI0)) {
            DL_SPI_transmitData16(SPI0, frame_encode(tx[txCount]));
            txCount++;
        }

        /* Pull every frame that has arrived. */
        if (!DL_SPI_isRXFIFOEmpty(SPI0)) {
            uint16_t frame = DL_SPI_receiveData16(SPI0);
            uint8_t  data;

#if (INJECT_FAULT_EVERY_N > 0U)
            /* Test hook: corrupt one data bit of frame 5 every Nth transfer. */
            if (((xferNo % INJECT_FAULT_EVERY_N) == 0U) && (rxCount == 5U)) {
                frame ^= (uint16_t) (1U << 1);   /* flip D0 */
            }
#endif

            if (!frame_decode(frame, &data)) {
                res.parityErrors++;
                uart_puts("  PARITY ERROR: byte ");
                uart_putdec(rxCount);
                uart_puts(", raw frame 0x");
                uart_puthex(frame & 0x1FFU, 3U);
                uart_puts(", data 0x");
                uart_puthex(data, 2U);
                uart_puts(", parity bit ");
                uart_putdec(frame & 1U);
                uart_puts(" (expected ");
                uart_putdec(even_parity_bit(data));
                uart_puts(")\n");
            }
            rx[rxCount] = data;
            rxCount++;
        }
    }

    /* The last RX frame is in the FIFO, so its bits have been clocked. Wait
     * half an SCLK more for the trailing clock edge before releasing CS.   */
    DL_Common_delayCycles(CS_GUARD_CYCLES);
    DL_GPIO_setPins(CS_PORT, CS_PIN);                      /* CS inactive */

    if (DL_SPI_getRawInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW) != 0U) {
        res.rxOverflow = true;
        DL_SPI_clearInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW);
    }

    return res;
}

/* ------------------------------------------------------------------------- */
/* main                                                                      */
/* ------------------------------------------------------------------------- */

int main(void)
{
    uint8_t  txBuf[BUF_LEN];
    uint8_t  rxBuf[BUF_LEN];
    uint32_t xferNo      = 0U;
    uint32_t totalErrors = 0U;

    /* Clock tree: leave reset defaults (SYSOSC 32 MHz -> MCLK/ULPCLK 32 MHz). */
    power_up();
    pins_init();
    uart_init();
    spi_init();

    for (uint8_t i = 0U; i < BUF_LEN; i++) {
        txBuf[i] = (uint8_t) (i * 0x11U);      /* 0x00, 0x11, ... 0xFF */
    }

    uart_puts("\nMSPM0G3507 SPI0 1 MHz, 8 data + even parity (9-bit frames)\n");

    (void) SysTick_Config(CPU_CLK_HZ / 1000UL);    /* 1 ms tick (CMSIS) */

    while (1) {
        while (!g_secondDue) {
            __WFI();                               /* sleep until next tick */
        }
        g_secondDue = false;

        xferNo++;
        xfer_result_t r = spi_transfer_parity(txBuf, rxBuf, BUF_LEN, xferNo);
        totalErrors += r.parityErrors;

        uart_puts("xfer #");
        uart_putdec(xferNo);
        uart_puts(": ");
        uart_putdec(BUF_LEN);
        uart_puts(" frames, parity errors ");
        uart_putdec(r.parityErrors);
        uart_puts(", total ");
        uart_putdec(totalErrors);
        if (r.rxOverflow) {
            uart_puts(", RX OVERFLOW");
        }
        uart_puts("\n");

        /* Vary the payload so successive transfers differ. */
        for (uint8_t i = 0U; i < BUF_LEN; i++) {
            txBuf[i]++;
        }
    }
}
```

## 6. Notes and limits

- **What parity can and cannot detect:** a single parity bit catches any **odd** number of flipped bits in a frame (1, 3, 5...). It misses an even number of flips (two bits flipped cancel each other out). If you need to catch multi-bit errors, add a CRC over the 16-byte block on top of the per-frame parity.
- **Loopback limitation:** in loopback, the controller checks its own transmitted parity, which proves the encoder, the decoder and the wiring. A real peripheral must generate parity on the bytes it sends back on POCI in the same 9-bit layout.
- **Data size:** `DL_SPI_DATA_SIZE_9` is valid because MSPM0 SPI supports 4- to 16-bit frames. TX/RX use the 16-bit FIFO accessors (`DL_SPI_transmitData16` / `DL_SPI_receiveData16`).
- **To do before relying on this:**
  - Confirm the pin and IOMUX constants against SysConfig.
  - Map the errata rows in section 2 to the IDs in TI's current MSPM0G350x errata sheet for revision D. I could not open that document under this task's rules.
