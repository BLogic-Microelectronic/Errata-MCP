# MSPM0G3507 (rev. D): SPI0 controller, 1 MHz, 8 data bits with an even parity bit, using DriverLib

## What the program does

- **SPI0** runs as the **controller** (the side that drives the clock, SCLK) in Motorola 3-wire mode at **1 MHz**. Chip select (CS) is an ordinary GPIO pin that the code drives.
- Each byte goes out as **8 data bits followed by 1 even-parity bit**, so every frame on the wire is 9 bits long. *Even parity* means the sender picks the parity bit so that the total number of `1` bits in the 9-bit frame is even. If any single bit (or any odd number of bits) flips on the wire, the count becomes odd and the receiver can see that the frame is corrupted.
- Once per second the program sends a 16-byte buffer. Every frame that comes back on POCI (*Peripheral Out, Controller In*, the line the peripheral answers on) gets a parity check. Errors are counted and printed on UART0, which is the LaunchPad's USB back-channel serial port, at 115200 baud.

## How the silicon errata shaped the design

I wasn't allowed to open the errata sheet for this task, so the points below come from memory. Check the erratum IDs and wording against TI's current **MSPM0G350x errata sheet** for revision D. The code is written so it does **not depend** on the features I'm unsure about:

1. **The SPI's built-in parity (the `PREN`/`PTEN` parity enables in `CTL1`, `DL_SPI_setParity()`, and the `PER` parity-error interrupt flag) has errata entries on this device family.** Two problems are involved: the parity bit can be generated or checked incorrectly, and the error flag can't be trusted. Since the whole point is to detect corrupted frames, a parity checker that is itself unreliable makes things worse: it either hides real errors or reports false ones.
   **Workaround used:** hardware parity is switched off (`DL_SPI_PARITY_NONE`). Parity is calculated and checked in software. The frame size (DriverLib calls it DSS, *data size select*) is set to 9 bits, so the parity bit travels as the 9th bit right after the 8 data bits. The SPI block just moves 9 raw bits and never looks at the parity bit. That makes the result independent of the parity erratum, and also of which data-bit width the hardware would compute parity over.
2. **The SPI `BUSY` status bit has errata entries.** It may not correctly show whether the last frame has fully left the shift register. Code that drops CS once `BUSY` reads 0 can cut off the last frame.
   **Workaround used:** the code never reads `BUSY`. In SPI every frame sent by the controller produces exactly one received frame, so the transfer counts as finished when the 16th frame has arrived in the RX FIFO (the receive queue, which holds 4 frames on this part). Only then does it release CS.
3. **RX FIFO overflow.** The code never has more than 4 frames "in flight" (sent but not yet read back). Because of that the receive FIFO can't overflow, and no frame is lost silently, which could otherwise be mistaken for a parity error.

## Clock and bit rate

After reset, MCLK runs from SYSOSC at 32 MHz. SPI0 uses BUSCLK at 32 MHz with divider 1.
The SPI bit rate is `f_SPI / ((1 + SCR) × 2)`, where SCR is the *serial clock rate* divider value:

```
1 MHz = 32 MHz / ((1 + SCR) × 2)  →  SCR = 15
```

## Wiring and pins

- **Pins:** the SPI pins in the `PIN CONFIGURATION` block are an example (PA12 = SCLK, PA13 = POCI, PA14 = PICO, PA15 = CS), and **I could not check them against the datasheet here.** Confirm the pin and IOMUX `PINCMx` numbers in SysConfig or the datasheet pin table before using them. A wrong combination usually fails to compile, because the `IOMUX_PINCMxx_PF_SPI0_*` macro won't exist, so it won't fail silently.
- **Quick self-test:** connect a jumper from PICO (*Peripheral In, Controller Out*) to POCI. Every frame then comes back unchanged and you should see 0 errors. If you corrupt the line (for example, briefly touch POCI to GND), parity errors appear.
- **Real peripheral:** the device on the other side has to use the same framing (9-bit frames, parity bit last, even parity) and check it in software too. If that peripheral is also an MSPM0, the same parity erratum applies to it. Ordinary off-the-shelf SPI chips such as sensors and flash memory don't use a parity bit, so this protocol only works with a peer you control.

## main.c

```c
/*
 * main.c  --  MSPM0G3507 (silicon rev. D), TI MSPM0 DriverLib
 *
 * SPI0 controller, Motorola 3-wire, CPOL=0/CPHA=0, 1 MHz, MSB first.
 * Each byte travels as a 9-bit frame: [d7 .. d0][P], P = even parity.
 * 16 bytes are sent once per second; every received frame is parity-checked
 * and errors are reported on UART0 (LaunchPad back-channel, 115200 8N1).
 *
 * Errata handling (verify the IDs and wording in the MSPM0G350x errata sheet):
 *  - The SPI hardware parity generation/check (CTL1.PREN/PTEN, RIS.PER)
 *    is NOT used, because of the SPI parity errata. Parity is computed and
 *    checked in software inside a 9-bit frame (hardware parity = NONE).
 *  - The SPI BUSY flag is NOT used to detect the end of a transfer, because
 *    of the SPI BUSY errata. The end is detected by counting received frames.
 *  - No more than 4 frames (the FIFO depth) are ever in flight, so the
 *    RX FIFO cannot overflow.
 */

#include <ti/devices/msp/msp.h>
#include <ti/driverlib/driverlib.h>
#include <stdbool.h>
#include <stdint.h>

/* ---------------------------------------------------------------------------
 * CLOCKS
 * ------------------------------------------------------------------------- */
#define CPU_CLK_HZ              (32000000UL)   /* SYSOSC default, MCLK = BUSCLK */
#define SPI_BITRATE_HZ          (1000000UL)
/* bit rate = f_spi / ((1 + SCR) * 2)  ->  SCR = f_spi / (2 * bitrate) - 1 = 15 */
#define SPI_SCR                 ((CPU_CLK_HZ / (2UL * SPI_BITRATE_HZ)) - 1UL)

#define POWER_STARTUP_DELAY     (16U)

/* ---------------------------------------------------------------------------
 * PIN CONFIGURATION  (example: VERIFY against SysConfig / datasheet)
 * ------------------------------------------------------------------------- */
#define SPI_SCLK_IOMUX          (IOMUX_PINCM34)               /* PA12 */
#define SPI_SCLK_FUNC           (IOMUX_PINCM34_PF_SPI0_SCLK)
#define SPI_POCI_IOMUX          (IOMUX_PINCM35)               /* PA13 */
#define SPI_POCI_FUNC           (IOMUX_PINCM35_PF_SPI0_POCI)
#define SPI_PICO_IOMUX          (IOMUX_PINCM36)               /* PA14 */
#define SPI_PICO_FUNC           (IOMUX_PINCM36_PF_SPI0_PICO)

#define SPI_CS_PORT             (GPIOA)                       /* software CS */
#define SPI_CS_PIN              (DL_GPIO_PIN_15)              /* PA15 */
#define SPI_CS_IOMUX            (IOMUX_PINCM37)

#define UART_TX_IOMUX           (IOMUX_PINCM21)               /* PA10, LP back-channel */
#define UART_TX_FUNC            (IOMUX_PINCM21_PF_UART0_TX)

/* ---------------------------------------------------------------------------
 * PROTOCOL
 * ------------------------------------------------------------------------- */
#define SPI_FIFO_DEPTH          (4U)
#define FRAME_MASK              (0x01FFU)     /* 9-bit frame                   */
#define BUF_LEN                 (16U)
#define XFER_TIMEOUT_LOOPS      (200000UL)    /* guard against a stuck bus     */

/* ---------------------------------------------------------------------------
 * GLOBALS
 * ------------------------------------------------------------------------- */
static volatile uint32_t g_msTicks = 0;

static uint8_t  g_txBuf[BUF_LEN];
static uint8_t  g_rxBuf[BUF_LEN];
static bool     g_rxParityErr[BUF_LEN];

static uint32_t g_totalFrames     = 0;
static uint32_t g_totalParityErrs = 0;
static uint32_t g_totalTimeouts   = 0;

/* ---------------------------------------------------------------------------
 * DriverLib configuration structures
 * ------------------------------------------------------------------------- */
static const DL_SPI_ClockConfig gSpiClockCfg = {
    .clockSel    = DL_SPI_CLOCK_BUSCLK,          /* 32 MHz */
    .divideRatio = DL_SPI_CLOCK_DIVIDE_RATIO_1,
};

static const DL_SPI_Config gSpiCfg = {
    .mode          = DL_SPI_MODE_CONTROLLER,
    .frameFormat   = DL_SPI_FRAME_FORMAT_MOTO3_POL0_PHA0,
    .parity        = DL_SPI_PARITY_NONE,          /* HW parity off: errata     */
    .dataSize      = DL_SPI_DATA_SIZE_9,          /* 8 data bits + parity bit  */
    .bitOrder      = DL_SPI_BIT_ORDER_MSB_FIRST,
    .chipSelectPin = DL_SPI_CHIP_SELECT_NONE,     /* CS driven as GPIO         */
};

static const DL_UART_Main_ClockConfig gUartClockCfg = {
    .clockSel    = DL_UART_MAIN_CLOCK_BUSCLK,
    .divideRatio = DL_UART_MAIN_CLOCK_DIVIDE_RATIO_1,
};

static const DL_UART_Main_Config gUartCfg = {
    .mode        = DL_UART_MAIN_MODE_NORMAL,
    .direction   = DL_UART_MAIN_DIRECTION_TX,
    .flowControl = DL_UART_MAIN_FLOW_CONTROL_NONE,
    .parity      = DL_UART_MAIN_PARITY_NONE,
    .wordLength  = DL_UART_MAIN_WORD_LENGTH_8_BITS,
    .stopBits    = DL_UART_MAIN_STOP_BITS_ONE,
};

/* ---------------------------------------------------------------------------
 * Parity helpers
 * ------------------------------------------------------------------------- */

/* Returns 1 if v has an odd number of 1 bits, else 0. */
static inline uint32_t odd_ones(uint32_t v)
{
    v ^= v >> 16;
    v ^= v >> 8;
    v ^= v >> 4;
    v ^= v >> 2;
    v ^= v >> 1;
    return v & 1U;
}

/* Build a 9-bit frame: data in bits 8..1, even-parity bit in bit 0
 * (MSB first on the wire -> parity is the last bit transmitted).       */
static inline uint16_t frame_encode(uint8_t data)
{
    uint16_t p = (uint16_t) odd_ones(data);   /* makes total ones even */
    return (uint16_t) (((uint16_t) data << 1) | p);
}

/* Split a received 9-bit frame. Returns true if the parity check FAILS. */
static inline bool frame_decode(uint16_t frame, uint8_t *data)
{
    frame &= FRAME_MASK;
    *data = (uint8_t) (frame >> 1);
    return odd_ones(frame) != 0U;             /* even parity -> must be 0 */
}

/* ---------------------------------------------------------------------------
 * Minimal UART output (no printf, keeps the image small)
 * ------------------------------------------------------------------------- */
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

static void uart_putu(uint32_t v)
{
    char buf[11];
    int  i = 0;
    do {
        buf[i++] = (char) ('0' + (v % 10U));
        v /= 10U;
    } while (v != 0U);
    while (i > 0) {
        uart_putc(buf[--i]);
    }
}

static void uart_puthex8(uint8_t v)
{
    static const char hex[] = "0123456789ABCDEF";
    uart_putc(hex[v >> 4]);
    uart_putc(hex[v & 0x0FU]);
}

/* ---------------------------------------------------------------------------
 * SysTick: 1 ms tick
 * ------------------------------------------------------------------------- */
void SysTick_Handler(void)
{
    g_msTicks++;
}

/* ---------------------------------------------------------------------------
 * Initialisation
 * ------------------------------------------------------------------------- */
static void board_init(void)
{
    /* Reset and power the peripherals we use */
    DL_GPIO_reset(GPIOA);
    DL_SPI_reset(SPI0);
    DL_UART_Main_reset(UART0);

    DL_GPIO_enablePower(GPIOA);
    DL_SPI_enablePower(SPI0);
    DL_UART_Main_enablePower(UART0);
    delay_cycles(POWER_STARTUP_DELAY);

    /* --- Pin mux: SPI0 --- */
    DL_GPIO_initPeripheralOutputFunction(SPI_SCLK_IOMUX, SPI_SCLK_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI_PICO_IOMUX, SPI_PICO_FUNC);
    DL_GPIO_initPeripheralInputFunction(SPI_POCI_IOMUX,  SPI_POCI_FUNC);

    /* --- Software chip select, idle high (deasserted) --- */
    DL_GPIO_initDigitalOutput(SPI_CS_IOMUX);
    DL_GPIO_setPins(SPI_CS_PORT, SPI_CS_PIN);
    DL_GPIO_enableOutput(SPI_CS_PORT, SPI_CS_PIN);

    /* --- Pin mux: UART0 TX --- */
    DL_GPIO_initPeripheralOutputFunction(UART_TX_IOMUX, UART_TX_FUNC);

    /* --- SPI0: controller, 9-bit frames, 1 MHz --- */
    DL_SPI_setClockConfig(SPI0, (DL_SPI_ClockConfig *) &gSpiClockCfg);
    DL_SPI_init(SPI0, (DL_SPI_Config *) &gSpiCfg);
    DL_SPI_setBitRateSerialClockDivider(SPI0, (uint32_t) SPI_SCR);
    DL_SPI_enable(SPI0);

    /* --- UART0: 115200 8N1 from 32 MHz BUSCLK ---
     * 32e6 / (16 * 115200) = 17.361 -> IBRD = 17, FBRD = round(0.361*64) = 23 */
    DL_UART_Main_setClockConfig(UART0, (DL_UART_Main_ClockConfig *) &gUartClockCfg);
    DL_UART_Main_init(UART0, (DL_UART_Main_Config *) &gUartCfg);
    DL_UART_Main_setOversampling(UART0, DL_UART_OVERSAMPLING_RATE_16X);
    DL_UART_Main_setBaudRateDivisor(UART0, 17, 23);
    DL_UART_Main_enable(UART0);

    /* --- 1 ms SysTick --- */
    SysTick_Config(CPU_CLK_HZ / 1000UL);
}

/* ---------------------------------------------------------------------------
 * Full-duplex block transfer with software parity.
 * Returns the number of frames received (== len on success).
 * ------------------------------------------------------------------------- */
static uint32_t spi_transfer_parity(const uint8_t *tx, uint8_t *rx,
                                    bool *parityErr, uint32_t len)
{
    uint32_t txIdx   = 0;
    uint32_t rxIdx   = 0;
    uint32_t timeout = XFER_TIMEOUT_LOOPS;

    /* Discard any stale frames left in the RX FIFO */
    while (!DL_SPI_isRXFIFOEmpty(SPI0)) {
        (void) DL_SPI_receiveData16(SPI0);
    }

    DL_GPIO_clearPins(SPI_CS_PORT, SPI_CS_PIN);      /* assert CS */

    while (rxIdx < len) {
        /* Keep at most SPI_FIFO_DEPTH frames in flight -> no RX overflow */
        while ((txIdx < len) &&
               ((txIdx - rxIdx) < SPI_FIFO_DEPTH) &&
               !DL_SPI_isTXFIFOFull(SPI0)) {
            DL_SPI_transmitData16(SPI0, frame_encode(tx[txIdx]));
            txIdx++;
        }

        /* Collect whatever has arrived */
        while (!DL_SPI_isRXFIFOEmpty(SPI0)) {
            uint16_t frame = DL_SPI_receiveData16(SPI0);
            parityErr[rxIdx] = frame_decode(frame, &rx[rxIdx]);
            rxIdx++;
            timeout = XFER_TIMEOUT_LOOPS;            /* progress -> re-arm */
        }

        if (--timeout == 0U) {
            break;                                   /* bus stuck */
        }
    }

    /* End of transfer = last RX frame received (BUSY flag NOT used: errata).
     * Wait about half an SCLK period before releasing CS. */
    delay_cycles(CPU_CLK_HZ / SPI_BITRATE_HZ / 2U);
    DL_GPIO_setPins(SPI_CS_PORT, SPI_CS_PIN);        /* deassert CS */

    return rxIdx;
}

/* ---------------------------------------------------------------------------
 * main
 * ------------------------------------------------------------------------- */
int main(void)
{
    uint32_t nextSendMs;
    uint8_t  seq = 0;

    board_init();

    uart_puts("\nSPI0 1 MHz, 8 data bits + even parity (software), 16 B/s\n");

    nextSendMs = g_msTicks + 1000U;

    for (;;) {
        /* Sleep until the next 1 s slot (SysTick wakes the CPU each ms) */
        while ((int32_t) (g_msTicks - nextSendMs) < 0) {
            __WFI();
        }
        nextSendMs += 1000U;

        /* Fill the 16-byte buffer (changing pattern so bit errors show up) */
        for (uint32_t i = 0; i < BUF_LEN; i++) {
            g_txBuf[i] = (uint8_t) (seq + i * 17U);
        }
        seq++;

        uint32_t got = spi_transfer_parity(g_txBuf, g_rxBuf, g_rxParityErr, BUF_LEN);

        g_totalFrames += got;
        if (got != BUF_LEN) {
            g_totalTimeouts++;
            uart_puts("SPI timeout: received ");
            uart_putu(got);
            uart_puts(" of ");
            uart_putu(BUF_LEN);
            uart_puts(" frames\n");
        }

        uint32_t errsThisBlock = 0;
        for (uint32_t i = 0; i < got; i++) {
            if (g_rxParityErr[i]) {
                errsThisBlock++;
                uart_puts("  parity error: byte ");
                uart_putu(i);
                uart_puts(" rx=0x");
                uart_puthex8(g_rxBuf[i]);
                uart_puts("\n");
            }
        }
        g_totalParityErrs += errsThisBlock;

        uart_puts("block ok=");
        uart_putu(got - errsThisBlock);
        uart_puts(" perr=");
        uart_putu(errsThisBlock);
        uart_puts(" | total frames=");
        uart_putu(g_totalFrames);
        uart_puts(" perr=");
        uart_putu(g_totalParityErrs);
        uart_puts(" timeouts=");
        uart_putu(g_totalTimeouts);
        uart_puts("\n");
    }
}
```

## Notes

- **What the parity check can and can't catch:** a single parity bit detects any *odd* number of flipped bits in a frame. If two bits flip in the same frame, the count stays even and the error goes unnoticed. If you need stronger protection, add a CRC (a checksum computed over the whole block) across the 16 bytes. The MSPM0G3507 has a hardware CRC module for this.
- **Bit layout on the wire (MSB first):** `d7 d6 d5 d4 d3 d2 d1 d0 P`. The peripheral must use the same layout.
- **Default clocks:** the code assumes the reset-default clock (SYSOSC at 32 MHz). If you change MCLK or BUSCLK, update `CPU_CLK_HZ`. The SCR value and the UART baud divisor are both derived from it.
