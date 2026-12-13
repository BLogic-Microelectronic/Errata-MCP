# MSPM0G3507: SPI0 controller, 1 MHz, 8-bit data with an even parity bit on every frame

## 1. Before the code: what I could and could not check

This answer was written **offline**: no datasheet, Technical Reference Manual (TRM), errata sheet or SysConfig was open. That matters for two things:

1. **Errata IDs.** I am not citing erratum numbers (`SPI_ERR_xx` and so on), because I could not look them up and a wrong ID is worse than none. Instead, the design below avoids every SPI area where I know (or strongly suspect) the MSPM0G errata sheet has problems for this family, so it stays correct whether or not a particular erratum applies to revision D. Section 5 lists what to check in the "MSPM0G350x Microcontrollers Errata" document on ti.com (look at its "affected revisions" table for rev D).
2. **Pin numbers.** The `IOMUX_PINCMxx` pin assignments for SPI0 and UART0 are the ones I believe the LP-MSPM0G3507 LaunchPad uses, but you must confirm them in SysConfig or the datasheet pin table. They are all collected as macros at the top of `main.c`. If a name is wrong, the build fails at compile time (it does not fail silently).

## 2. Design decisions (and why)

### 2.1 Parity is done in software, in a 9-bit SPI frame

Terms first:

- **Frame**: one unit that SPI shifts out, here one byte of payload.
- **Even parity**: one extra bit chosen so that the total number of `1` bits (data + parity) is even. If one bit flips on the wire, the count becomes odd, and the receiver sees a **parity error**.
- **DSS (Data Size Select)**: the SPI register field that sets how many bits one frame has (4 to 16 on MSPM0).

The MSPM0 SPI module has a hardware parity feature (DriverLib `DL_SPI_PARITY_EVEN`, `PTEN`/`PREN`/`PES` bits in `CTL1`, and a `PER` parity-error interrupt). **I deliberately do not use it**, for these reasons:

- The SPI parity logic is one of the areas I remember being affected by MSPM0G errata. Since I could not verify the exact erratum text or which revisions it covers, relying on it for "corrupted frames are detected" would be a guess.
- How the hardware parity bit fits into the frame (whether it is counted inside DSS or added on top of it) affects how the other device must be configured. Doing it in software makes the wire format explicit and identical on both sides, including on a non-TI device on the other end.

The wire format is therefore:

```
 bit:   8   7   6   5   4   3   2   1   0      (MSB first on the wire)
       d7  d6  d5  d4  d3  d2  d1  d0   P      P = even parity of d7..d0
```

- The **payload is still 8 bits** (the "8-bit frames" requirement). The SPI module is set to **DSS = 9 bits** so that the parity bit travels in the same frame, directly after the data.
- The parity bit is the **last bit clocked** (LSB, MSB-first order), so the byte itself arrives exactly as a plain 8-bit SPI byte would.
- Each frame takes 9 SCLK cycles. At 1 MHz that is 9 µs per frame.
- The device on the other end must use the same format (9-bit frames, or the same packing done by hand). `spi_encode()` and `spi_decode()` in the code are the two helpers it needs.

### 2.2 End of transfer is detected by counting received frames, not by the BUSY flag

On a controller, every frame sent also clocks one frame in (SPI is full duplex). The code knows the transfer is over when it has read 16 frames from the RX FIFO. It does **not** poll the SPI `BUSY` status bit to decide when to release chip select. BUSY-flag timing is a classic errata area on SPI peripherals (including, as far as I remember, MSPM0), and counting RX frames is correct by construction.

### 2.3 Never more than 4 frames "in flight"

The RX FIFO holds 4 entries. The loop only writes a new TX frame when `sent - received < 4`, so the RX FIFO can never overflow, even if the CPU is interrupted. The RX-overflow raw status is still checked after every transfer and reported, as a second line of defence.

### 2.4 Chip select (CS) is a plain GPIO

Hardware CS behaviour between frames depends on the frame format and phase settings, and is another area where I would not trust my memory of errata without checking. A GPIO CS is held low for the whole 16-byte block and released only after the 16th frame has been received. This is deterministic.

### 2.5 Low power only uses SLEEP

Between transfers the CPU executes `WFI` (Wait For Interrupt) and stays in SLEEP mode, woken by SysTick every millisecond. STOP/STANDBY are not used, which avoids the clock-domain and wake-up errata that affect the deeper low-power modes.

### 2.6 Clocks

- SYSOSC runs at its default 32 MHz; MCLK = ULPCLK = 32 MHz.
- SPI0 and UART0 are clocked from **BUSCLK**. For a peripheral in power domain PD0, BUSCLK is ULPCLK (32 MHz here); in PD1 it is MCLK (also 32 MHz here). Either way it is 32 MHz in this configuration.
- SPI bit rate on MSPM0: `f_SCLK = f_SPI / ((1 + SCR) * 2)`, so `SCR = 32 MHz / (2 * 1 MHz) - 1 = 15`.
- UART 115200 baud with 16x oversampling: `32e6 / (16 * 115200) = 17.361` -> integer divider `IBRD = 17`, fractional `FBRD = round(0.361 * 64) = 23` (error < 0.1 %).

### 2.7 Self-test options

- `SPI_INTERNAL_LOOPBACK 1`: the SPI module's internal loopback connects PICO to POCI inside the chip, so you can test the whole parity chain on one LaunchPad with nothing connected.
- `INJECT_ERROR_EVERY_N_SECONDS`: every N seconds one bit of one frame is flipped before sending. The receiver must report exactly that frame. This proves that detection works rather than assuming it.

### 2.8 What parity can and cannot detect

Parity detects **any odd number of flipped bits** within one 9-bit frame (1, 3, 5...). It **misses** an even number of flips (2, 4...), and it cannot detect a frame that was lost entirely or a bit slip that shifts the whole stream. If you need stronger protection later, add a CRC over the 16-byte block; the per-frame parity can stay.

## 3. Hardware connections (verify pins in SysConfig)

| Signal | Pin (assumed) | Notes |
|---|---|---|
| SPI0 SCLK | PA12 (`IOMUX_PINCM34`) | controller output |
| SPI0 PICO | PA14 (`IOMUX_PINCM36`) | controller out, peripheral in |
| SPI0 POCI | PA13 (`IOMUX_PINCM35`) | peripheral out, controller in |
| CS (GPIO) | PA8 (`IOMUX_PINCM19`) | active low, driven by software |
| UART0 TX | PA10 (`IOMUX_PINCM21`) | LaunchPad XDS110 back-channel UART, 115200 8N1 |

SPI mode: Motorola 3-wire frame format (CS handled by GPIO), clock polarity 0, clock phase 0 (SPI mode 0), MSB first.

## 4. Complete `main.c`

Build with the MSPM0 SDK, device define `__MSPM0G3507__`, and DriverLib linked (e.g. a CCS/Keil/IAR or GCC project created from an SDK empty "nortos" DriverLib example, with any SysConfig-generated init removed or unused).

```c
/*
 * main.c - MSPM0G3507: SPI0 controller, 1 MHz, 8-bit payload + even parity bit
 *
 * Every SPI frame is 9 bits on the wire:
 *     [d7 d6 d5 d4 d3 d2 d1 d0 P]   (MSB first, P = even parity of d7..d0)
 *
 * Once per second a 16-byte buffer is sent. Every frame received back on POCI
 * is parity-checked and errors are reported on UART0 (115200 8N1).
 *
 * Design notes (see accompanying text):
 *  - Parity is generated/checked in software, NOT with the SPI hardware parity
 *    (PTEN/PREN/PES), so correctness does not depend on SPI-parity errata.
 *  - End-of-transfer = "16 frames received", never the SPI BUSY flag.
 *  - At most 4 frames in flight -> RX FIFO (4 deep) can never overflow.
 *  - CS is a GPIO held low for the whole block.
 *  - Only SLEEP (WFI) is used between transfers; no STOP/STANDBY.
 *
 * Clocks: SYSOSC 32 MHz -> MCLK = ULPCLK = BUSCLK = 32 MHz.
 */

#include <stdbool.h>
#include <stdint.h>

#include <ti/devices/msp/msp.h>
#include <ti/driverlib/driverlib.h>
#include <ti/driverlib/m0p/dl_core.h>

/* ------------------------------------------------------------------------- */
/* User configuration                                                         */
/* ------------------------------------------------------------------------- */

/* 1 = route PICO to POCI inside the SPI module (self-test, no wiring needed) */
#define SPI_INTERNAL_LOOPBACK          1

/* Flip one bit in one frame every N seconds to prove detection works.
 * 0 disables fault injection. */
#define INJECT_ERROR_EVERY_N_SECONDS   5U

#define CPU_CLK_HZ                     32000000UL   /* SYSOSC default        */
#define SPI_FUNC_CLK_HZ                32000000UL   /* BUSCLK, divide by 1   */
#define SPI_BITRATE_HZ                 1000000UL    /* 1 MHz SCLK            */

/* f_SCLK = f_SPI / ((1 + SCR) * 2)  ->  SCR = f_SPI / (2 * f_SCLK) - 1 = 15 */
#define SPI_SCR  ((SPI_FUNC_CLK_HZ / (2UL * SPI_BITRATE_HZ)) - 1UL)

#define BLOCK_LEN                      16U
#define SPI_FIFO_DEPTH                 4U

/* 9-bit frame: payload in bits 8..1, parity in bit 0 */
#define SPI_FRAME_BITS                 9U
#define SPI_FRAME_MASK                 0x01FFU

/* Software timeout for one 16-frame block. Nominal time is
 * 16 frames * 9 bits * 1 us = 144 us; allow a large margin. */
#define SPI_BLOCK_TIMEOUT_LOOPS        200000UL

/* ------------------------------------------------------------------------- */
/* Pin assignment -- VERIFY against SysConfig / datasheet pin table           */
/* ------------------------------------------------------------------------- */

/* SPI0 */
#define SPI0_SCLK_IOMUX     (IOMUX_PINCM34)                /* PA12 */
#define SPI0_SCLK_FUNC      (IOMUX_PINCM34_PF_SPI0_SCLK)
#define SPI0_PICO_IOMUX     (IOMUX_PINCM36)                /* PA14 */
#define SPI0_PICO_FUNC      (IOMUX_PINCM36_PF_SPI0_PICO)
#define SPI0_POCI_IOMUX     (IOMUX_PINCM35)                /* PA13 */
#define SPI0_POCI_FUNC      (IOMUX_PINCM35_PF_SPI0_POCI)

/* Chip select as plain GPIO (active low) */
#define CS_PORT             (GPIOA)
#define CS_PIN              (DL_GPIO_PIN_8)
#define CS_IOMUX            (IOMUX_PINCM19)                /* PA8  */

/* UART0 -> LaunchPad XDS110 back-channel */
#define UART0_TX_IOMUX      (IOMUX_PINCM21)                /* PA10 */
#define UART0_TX_FUNC       (IOMUX_PINCM21_PF_UART0_TX)
#define UART0_RX_IOMUX      (IOMUX_PINCM22)                /* PA11 */
#define UART0_RX_FUNC       (IOMUX_PINCM22_PF_UART0_RX)

/* 115200 baud @ 32 MHz, 16x oversampling: 32e6/(16*115200) = 17.361
 * IBRD = 17, FBRD = round(0.361 * 64) = 23 */
#define UART_IBRD           17U
#define UART_FBRD           23U

/* ------------------------------------------------------------------------- */
/* Timebase                                                                   */
/* ------------------------------------------------------------------------- */

static volatile uint32_t g_msTicks;
static volatile bool     g_secondElapsed;

void SysTick_Handler(void)
{
    g_msTicks++;
    if ((g_msTicks % 1000U) == 0U) {
        g_secondElapsed = true;
    }
}

/* ------------------------------------------------------------------------- */
/* Parity helpers (also what the peripheral on the other end needs)           */
/* ------------------------------------------------------------------------- */

/* Returns 1 if 'b' has an odd number of 1 bits, else 0.
 * Even parity bit = this value, so the 9-bit total has an even count. */
static inline uint8_t parity_bit_even(uint8_t b)
{
    b ^= (uint8_t)(b >> 4);
    b ^= (uint8_t)(b >> 2);
    b ^= (uint8_t)(b >> 1);
    return (uint8_t)(b & 1U);
}

/* 8-bit payload -> 9-bit frame [d7..d0 P] */
static inline uint16_t spi_encode(uint8_t data)
{
    return (uint16_t)(((uint16_t)data << 1) | parity_bit_even(data));
}

/* 9-bit frame -> payload; returns true if parity is correct.
 * Check: XOR of all 9 bits must be 0 for even parity. */
static inline bool spi_decode(uint16_t frame, uint8_t *data)
{
    uint8_t  d = (uint8_t)((frame >> 1) & 0xFFU);
    uint8_t  p = (uint8_t)(frame & 1U);

    *data = d;
    return (parity_bit_even(d) == p);
}

/* ------------------------------------------------------------------------- */
/* UART reporting (blocking, polled -- simple and errata-neutral)             */
/* ------------------------------------------------------------------------- */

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

static void uart_puthex(uint32_t v, uint8_t digits)
{
    static const char hex[] = "0123456789ABCDEF";
    while (digits-- > 0U) {
        uart_putc(hex[(v >> (4U * digits)) & 0xFU]);
    }
}

static void uart_putdec(uint32_t v)
{
    char buf[11];
    int  i = 0;

    do {
        buf[i++] = (char)('0' + (v % 10U));
        v /= 10U;
    } while (v != 0U);

    while (i > 0) {
        uart_putc(buf[--i]);
    }
}

/* ------------------------------------------------------------------------- */
/* Initialisation                                                             */
/* ------------------------------------------------------------------------- */

static void clocks_init(void)
{
    /* BOR threshold and SYSOSC at its 32 MHz base frequency.
     * MCLK = SYSOSC, ULPCLK = MCLK (both 32 MHz, ULPCLK limit is 40 MHz). */
    DL_SYSCTL_setBORThreshold(DL_SYSCTL_BOR_THRESHOLD_LEVEL_0);
    DL_SYSCTL_setSYSOSCFreq(DL_SYSCTL_SYSOSC_FREQ_BASE);

    /* 1 ms SysTick */
    DL_SYSTICK_config(CPU_CLK_HZ / 1000U);
}

static void power_init(void)
{
    DL_GPIO_reset(GPIOA);
    DL_SPI_reset(SPI0);
    DL_UART_Main_reset(UART0);

    DL_GPIO_enablePower(GPIOA);
    DL_SPI_enablePower(SPI0);
    DL_UART_Main_enablePower(UART0);

    /* Peripherals need a short delay after power-up before register access */
    delay_cycles(POWER_STARTUP_DELAY);
}

static void gpio_init(void)
{
    /* SPI0 pins */
    DL_GPIO_initPeripheralOutputFunction(SPI0_SCLK_IOMUX, SPI0_SCLK_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI0_PICO_IOMUX, SPI0_PICO_FUNC);
    DL_GPIO_initPeripheralInputFunction(SPI0_POCI_IOMUX, SPI0_POCI_FUNC);

    /* CS: GPIO output, idle high (deasserted) */
    DL_GPIO_initDigitalOutput(CS_IOMUX);
    DL_GPIO_setPins(CS_PORT, CS_PIN);
    DL_GPIO_enableOutput(CS_PORT, CS_PIN);

    /* UART0 pins */
    DL_GPIO_initPeripheralOutputFunction(UART0_TX_IOMUX, UART0_TX_FUNC);
    DL_GPIO_initPeripheralInputFunction(UART0_RX_IOMUX, UART0_RX_FUNC);
}

static void spi0_init(void)
{
    static const DL_SPI_ClockConfig clkCfg = {
        .clockSel    = DL_SPI_CLOCK_BUSCLK,          /* 32 MHz here          */
        .divideRatio = DL_SPI_CLOCK_DIVIDE_RATIO_1,
    };

    static const DL_SPI_Config spiCfg = {
        .mode          = DL_SPI_MODE_CONTROLLER,
        .frameFormat   = DL_SPI_FRAME_FORMAT_MOTO3_POL0_PHA0, /* mode 0, 3-wire */
        .parity        = DL_SPI_PARITY_NONE,  /* parity done in software      */
        .dataSize      = DL_SPI_DATA_SIZE_9,  /* 8 data bits + 1 parity bit   */
        .bitOrder      = DL_SPI_BIT_ORDER_MSB_FIRST, /* parity bit goes last  */
        .chipSelectPin = DL_SPI_CHIP_SELECT_NONE,    /* CS is a GPIO          */
    };

    DL_SPI_setClockConfig(SPI0, (DL_SPI_ClockConfig *) &clkCfg);
    DL_SPI_init(SPI0, (DL_SPI_Config *) &spiCfg);

    DL_SPI_setBitRateSerialClockDivider(SPI0, SPI_SCR);   /* 1 MHz */

#if SPI_INTERNAL_LOOPBACK
    DL_SPI_enableLoopbackMode(SPI0);
#endif

    DL_SPI_enable(SPI0);

    /* Drain anything left in the RX FIFO and clear stale status */
    while (!DL_SPI_isRXFIFOEmpty(SPI0)) {
        (void) DL_SPI_receiveData16(SPI0);
    }
    DL_SPI_clearInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW);
}

static void uart0_init(void)
{
    static const DL_UART_Main_ClockConfig clkCfg = {
        .clockSel    = DL_UART_MAIN_CLOCK_BUSCLK,
        .divideRatio = DL_UART_MAIN_CLOCK_DIVIDE_RATIO_1,
    };

    static const DL_UART_Main_Config uartCfg = {
        .mode        = DL_UART_MAIN_MODE_NORMAL,
        .direction   = DL_UART_MAIN_DIRECTION_TX_RX,
        .flowControl = DL_UART_MAIN_FLOW_CONTROL_NONE,
        .parity      = DL_UART_MAIN_PARITY_NONE,
        .wordLength  = DL_UART_MAIN_WORD_LENGTH_8_BITS,
        .stopBits    = DL_UART_MAIN_STOP_BITS_ONE,
    };

    DL_UART_Main_setClockConfig(UART0, (DL_UART_Main_ClockConfig *) &clkCfg);
    DL_UART_Main_init(UART0, (DL_UART_Main_Config *) &uartCfg);
    DL_UART_Main_setOversampling(UART0, DL_UART_OVERSAMPLING_RATE_16X);
    DL_UART_Main_setBaudRateDivisor(UART0, UART_IBRD, UART_FBRD);
    DL_UART_Main_enable(UART0);
}

/* ------------------------------------------------------------------------- */
/* SPI block transfer                                                         */
/* ------------------------------------------------------------------------- */

typedef enum {
    XFER_OK = 0,
    XFER_TIMEOUT,
    XFER_RX_OVERFLOW,
} xfer_status_t;

/*
 * Full-duplex transfer of 'len' 9-bit frames.
 *  - txFrames[i] is sent, rxFrames[i] is what was clocked in at the same time.
 *  - CS is held low for the whole block.
 *  - Completion = all 'len' frames received (BUSY flag is never used).
 *  - At most SPI_FIFO_DEPTH frames in flight, so the RX FIFO cannot overflow.
 */
static xfer_status_t spi_transfer_block(const uint16_t *txFrames,
                                        uint16_t *rxFrames,
                                        uint32_t len)
{
    uint32_t sent    = 0U;
    uint32_t rcvd    = 0U;
    uint32_t timeout = SPI_BLOCK_TIMEOUT_LOOPS;
    xfer_status_t status = XFER_OK;

    /* Clear leftovers from a previous (possibly aborted) block */
    while (!DL_SPI_isRXFIFOEmpty(SPI0)) {
        (void) DL_SPI_receiveData16(SPI0);
    }
    DL_SPI_clearInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW);

    DL_GPIO_clearPins(CS_PORT, CS_PIN);          /* assert CS (low) */

    while (rcvd < len) {
        /* Push a frame if there is room and we stay within FIFO depth */
        if ((sent < len) &&
            ((sent - rcvd) < SPI_FIFO_DEPTH) &&
            !DL_SPI_isTXFIFOFull(SPI0)) {
            DL_SPI_transmitData16(SPI0, (uint16_t)(txFrames[sent] & SPI_FRAME_MASK));
            sent++;
        }

        /* Pull every frame that has arrived */
        while (!DL_SPI_isRXFIFOEmpty(SPI0) && (rcvd < len)) {
            rxFrames[rcvd++] = (uint16_t)(DL_SPI_receiveData16(SPI0) & SPI_FRAME_MASK);
        }

        if (--timeout == 0U) {
            status = XFER_TIMEOUT;
            break;
        }
    }

    /* The last frame is complete once it is in the RX FIFO. Give the
     * peripheral half an SCLK period of CS hold time before releasing. */
    delay_cycles(CPU_CLK_HZ / SPI_BITRATE_HZ / 2U);
    DL_GPIO_setPins(CS_PORT, CS_PIN);            /* deassert CS (high) */

    if ((status == XFER_OK) &&
        (DL_SPI_getRawInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW) != 0U)) {
        DL_SPI_clearInterruptStatus(SPI0, DL_SPI_INTERRUPT_RX_OVERFLOW);
        status = XFER_RX_OVERFLOW;
    }

    return status;
}

/* ------------------------------------------------------------------------- */
/* main                                                                       */
/* ------------------------------------------------------------------------- */

int main(void)
{
    uint8_t  txData[BLOCK_LEN];
    uint16_t txFrames[BLOCK_LEN];
    uint16_t rxFrames[BLOCK_LEN];

    uint32_t seconds          = 0U;
    uint32_t totalFrames      = 0U;
    uint32_t totalParityErrs  = 0U;
    uint32_t totalXferErrs    = 0U;

    power_init();
    clocks_init();
    gpio_init();
    spi0_init();
    uart0_init();

    uart_puts("\nMSPM0G3507 SPI0 1 MHz, 8 data bits + even parity (9-bit frames)\n");
#if SPI_INTERNAL_LOOPBACK
    uart_puts("Internal loopback: ON\n");
#endif

    /* Test pattern */
    for (uint32_t i = 0U; i < BLOCK_LEN; i++) {
        txData[i] = (uint8_t)(0xA0U + i);
    }

    while (1) {
        /* Sleep until the next 1-second mark (SLEEP mode only, woken by SysTick) */
        while (!g_secondElapsed) {
            __WFI();
        }
        g_secondElapsed = false;
        seconds++;

        /* Build the 9-bit frames */
        for (uint32_t i = 0U; i < BLOCK_LEN; i++) {
            txFrames[i] = spi_encode(txData[i]);
        }

#if (INJECT_ERROR_EVERY_N_SECONDS > 0U)
        /* Fault injection: flip data bit d3 of one frame (bit 4 of the
         * 9-bit word). The receiver must flag exactly this frame. */
        uint32_t injectedIdx = BLOCK_LEN;   /* BLOCK_LEN = none */
        if ((seconds % INJECT_ERROR_EVERY_N_SECONDS) == 0U) {
            injectedIdx = seconds % BLOCK_LEN;
            txFrames[injectedIdx] ^= (uint16_t)(1U << 4);
        }
#endif

        xfer_status_t st = spi_transfer_block(txFrames, rxFrames, BLOCK_LEN);

        if (st != XFER_OK) {
            totalXferErrs++;
            uart_puts("[t=");
            uart_putdec(seconds);
            uart_puts(st == XFER_TIMEOUT ? "s] SPI timeout\n"
                                         : "s] SPI RX overflow\n");
            continue;
        }

        /* Check parity of every received frame */
        uint32_t blockErrs = 0U;
        for (uint32_t i = 0U; i < BLOCK_LEN; i++) {
            uint8_t rxByte;
            totalFrames++;

            if (!spi_decode(rxFrames[i], &rxByte)) {
                blockErrs++;
                totalParityErrs++;
                uart_puts("[t=");
                uart_putdec(seconds);
                uart_puts("s] PARITY ERROR frame ");
                uart_putdec(i);
                uart_puts(": raw=0x");
                uart_puthex(rxFrames[i], 3U);
                uart_puts(" data=0x");
                uart_puthex(rxByte, 2U);
                uart_puts(" p=");
                uart_putc((char)('0' + (rxFrames[i] & 1U)));
                uart_puts("\n");
            }
        }

#if (INJECT_ERROR_EVERY_N_SECONDS > 0U)
        if (injectedIdx < BLOCK_LEN) {
            uart_puts("  (fault injected in frame ");
            uart_putdec(injectedIdx);
            uart_puts(")\n");
        }
#endif

        uart_puts("[t=");
        uart_putdec(seconds);
        uart_puts("s] block done, parity errors: ");
        uart_putdec(blockErrs);
        uart_puts(" | total frames ");
        uart_putdec(totalFrames);
        uart_puts(", parity errors ");
        uart_putdec(totalParityErrs);
        uart_puts(", transfer errors ");
        uart_putdec(totalXferErrs);
        uart_puts("\n");

        /* Change the pattern a little each second */
        for (uint32_t i = 0U; i < BLOCK_LEN; i++) {
            txData[i]++;
        }
    }
}
```

### Expected output with loopback on and fault injection every 5 s

```
[t=1s] block done, parity errors: 0 | total frames 16, parity errors 0, transfer errors 0
...
[t=5s] PARITY ERROR frame 5: raw=0x...
  (fault injected in frame 5)
[t=5s] block done, parity errors: 1 | total frames 80, parity errors 1, transfer errors 0
```

Once this works, set `SPI_INTERNAL_LOOPBACK` to 0 and `INJECT_ERROR_EVERY_N_SECONDS` to 0, and connect the real peripheral.

## 5. What the peripheral side must do

The device on the other end must:

1. Use SPI mode 0, MSB first, **9-bit frames** (or, if it only supports 8/16-bit frames, use 16-bit frames on both sides and keep the same `[d7..d0 P]` packing in the low 9 bits; then change `DL_SPI_DATA_SIZE_9` to `DL_SPI_DATA_SIZE_16` and adjust `SPI_FRAME_MASK`).
2. Check every received frame with `spi_decode()`.
3. Send its own reply frames built with `spi_encode()`, because the controller checks parity on everything it receives on POCI.

## 6. Errata checklist for MSPM0G3507 rev D (to confirm in the errata sheet)

Because I could not open the errata document, here is what to look for and how this code already handles it:

| Area to check in the errata sheet | How this code avoids depending on it |
|---|---|
| SPI hardware parity (generation, checking, `PER` flag) | Hardware parity is off (`DL_SPI_PARITY_NONE`); parity is computed and checked in software |
| SPI `BUSY` status timing | Never read; completion = 16 frames received |
| SPI hardware chip select behaviour between frames | Hardware CS not used (`DL_SPI_CHIP_SELECT_NONE`), GPIO CS instead |
| SPI RX FIFO overflow / FIFO level flags | At most 4 frames in flight; overflow raw status still checked and reported |
| SPI peripheral-mode or RX-timeout issues | Controller mode only; RX timeout not used |
| Low-power wake-up (STOP/STANDBY) issues | Only SLEEP (`WFI`) is used |
| UART | Plain polled TX at 115200, no DMA, no low-power UART features |

If the errata sheet shows a further SPI controller-mode item affecting rev D (for example around specific frame formats or clock dividers), the places to change are `spi0_init()` and `spi_transfer_block()`; everything else is independent of the SPI hardware details.
