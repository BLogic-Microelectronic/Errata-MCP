# MSPM0G3507 (rev D): SPI0 controller, 1 MHz, 8 data bits + even parity per frame

## What the errata change in this design

I checked the TI errata document for this chip family (SLAZ742 rev H, 2026-08-31; it covers MSPM0G3x0x and MSPM0G1x0x, silicon revisions B, C and D). Three entries shape the code.

### 1. SPI_ERR_01: SPI hardware parity does not work (rev D is affected, no fixed revision)

The erratum says:

> "The SPI parity modes controlled by PTEN and PREN in CTL1 are not functional."

Its workaround:

> "Do not enable hardware parity (PTEN or PREN in SPI CTL1); compute and check parity in software if needed."

- **PTEN** is the transmit-parity enable bit. When set, the SPI hardware would append a parity bit to each frame it sends.
- **PREN** is the receive-parity enable bit. When set, the hardware would check the parity bit of each frame it receives and raise a parity-error flag.

On rev D silicon neither bit works. If you set `.parity = DL_SPI_PARITY_EVEN` in the DriverLib config, your frames would not be protected. So the code:

- keeps `.parity = DL_SPI_PARITY_NONE`, which leaves PTEN and PREN cleared;
- computes the parity bit in software before sending;
- checks it in software on every received frame.

**Consequence for the frame size.** *Even parity* means one extra bit is chosen so that the total number of `1` bits in the frame is even. An 8-bit SPI frame has no free bit for that, so the parity bit has to travel as a ninth bit. The MSPM0 SPI supports frame sizes from 4 to 16 bits, so the code uses **9-bit SPI frames**:

```
wire order (MSB first):  D7 D6 D5 D4 D3 D2 D1 D0 P
frame register value:    (byte << 1) | P,   P = D7 ^ D6 ^ ... ^ D0
```

Each frame still carries exactly one 8-bit data byte, which is the "8-bit frame" you asked for, and each byte has its own parity bit, as hardware parity would give you. The other device must also use 9-bit frames. (If the other device can only do 8-bit frames, the fallback is to send one extra "parity byte" after every 8 data bytes, where bit *i* is the parity of byte *i*. Detection stays per byte, but the parity is no longer inside each frame.)

### 2. SPI_ERR_02: first SPI clocks and bits missing after a low-power wake-up

> "After a wake-up from a low-power state, the first few clocks and data bits of the first byte sent are not propagated, so that byte can be corrupted."

The program is idle for most of each second, which invites a `__WFI()` (Wait For Interrupt: the instruction that puts the CPU to sleep until an interrupt arrives). Here that would corrupt the first frame of every burst. The code avoids it by **not entering a low-power mode at all**: it spins on a SysTick millisecond counter. If you add `__WFI()` later, apply the erratum's workaround: "Disable the SPI before WFI and enable it again after wake-up."

### 3. CPU_ERR_03: the prefetcher can fetch wrong instructions on low-power entry

> "A prefetch still pending when the device enters a low-power mode can fetch all zeros; if the wake-up path does not overwrite the prefetcher and cache, corrupted instructions can run."

The *prefetcher* is the hardware that reads flash ahead of the CPU so that instructions are ready in time. This is a second reason not to use WFI casually. Busy-waiting avoids it as well. If you do add low-power waits, the workaround is: "Clear the prefetch enable in CPUSS.CTL before low-power entry, read SHUTDNSTORE0, run WFI/WFE, and enable the prefetcher again after wake-up." CPU_ERR_02 adds that the SHUTDNSTORE access is what makes the disable actually take effect.

### Other errata I checked and why they don't change this code

| Erratum | Why it doesn't apply here |
|---|---|
| SPI_ERR_03 (CSCLR right-shifts RX data with SPH = 0) | Applies to *peripheral* (slave) mode. Our side is the controller. The code also uses SPH = 1 (SPI mode 1), so a peer that is itself an MSPM0G doesn't trigger it either. A parity check on each frame is the kind of per-frame check the erratum recommends. |
| SPI_ERR_04 (IDLE/BUSY toggles in peripheral receive-only mode, PHASE = 1) | Applies to peripheral receive-only mode. If the peer is an MSPM0G, configure it for transmit *and* receive, as the erratum says. |
| SPI_ERR_05, SPI_ERR_07 | Peripheral-mode RX timeout and underflow. Not used here. |
| SPI_ERR_10 (DMA on RX timeout) | No DMA is used. The transfer is polled. |
| SPI_ERR_06 (IDLE/BUSY wrong during a debug halt) | Applies only during debugging. Don't single-step through the transfer loop and trust `isBusy()`. |
| SYSOSC_ERR_0x (FCL mode) | FCL (the frequency-correction loop) is left off, and no low-power mode is used. |
| UART_ERR_xx (reporting UART) | They concern low-power modes, RX timeouts, multi-node, IrDA or EOT with RX disabled. The code uses plain polled TX in RUN mode, with TX and RX both enabled. |

---

## Clock and bit-rate maths

- After reset, MCLK runs from SYSOSC at **32 MHz**. SPI0 sits in power domain PD1 and is clocked from BUSCLK = MCLK = 32 MHz.
- The MSPM0 SPI bit rate is `f_SPI / ((1 + SCR) × 2)`, where *SCR* is the serial-clock-rate divider set by `DL_SPI_setBitRateSerialClockDivider()`.
- 32 MHz / ((1 + 15) × 2) = **1 MHz**, so SCR = 15.
- UART0 (for the report output) runs at 115200 baud from 32 MHz with 16× oversampling: 32 000 000 / (16 × 115200) = 17.361, so IBRD = 17 and FBRD = round(0.361 × 64) = 23.

## Wiring and the pins you must check

The pin assignments sit in one block at the top of `main.c`. **Check them against the MSPM0G3507 datasheet pin-mux table, or let SysConfig generate them, for your package and board.** I chose them without being able to check the pin table here.

- SPI0: SCLK, PICO (controller out), POCI (controller in), CS0.
- UART0 TX on PA10 is the LaunchPad's XDS110 back-channel UART, so the report appears on the USB virtual COM port at 115200-8-N-1.
- **Loopback self-test:** connect PICO directly to POCI. Every frame then comes back unchanged and the parity check should report 0 errors. Set `INJECT_ERROR_EVERY_N_CYCLES` to e.g. `5` to flip one data bit (without fixing the parity) every 5th burst, which proves the detector fires.

## main.c

```c
/*
 * main.c  --  MSPM0G3507, silicon revision D, TI MSPM0 DriverLib
 *
 * SPI0 controller, 1 MHz, one 8-bit data byte per frame protected by an
 * EVEN parity bit that is generated and checked in SOFTWARE.
 * A 16-byte buffer is sent once per second (full duplex). Every received
 * frame's parity is checked and errors are reported on UART0 (115200-8N1).
 *
 * Errata source: SLAZ742 rev H (2026-08-31), MSPM0G3x0x/MSPM0G1x0x errata.
 */

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include <ti/devices/msp/msp.h>
#include <ti/driverlib/driverlib.h>

/* ------------------------------------------------------------------------ */
/* Configuration                                                            */
/* ------------------------------------------------------------------------ */

#define CPUCLK_FREQ_HZ          (32000000UL)  /* SYSOSC default after reset   */
#define POWER_STARTUP_DELAY     (16U)         /* cycles after enablePower()   */

#define SPI_INST                SPI0
#define SPI_FIFO_DEPTH          (4U)          /* MSPM0 SPI TX/RX FIFO depth   */
#define SPI_SCR_1MHZ            (15U)         /* 32 MHz / ((1+15)*2) = 1 MHz  */

#define BURST_LEN               (16U)         /* bytes sent per second        */
#define BURST_PERIOD_MS         (1000U)

/* Set to N > 0 to corrupt one data bit every N-th burst (parity left as the
 * ORIGINAL byte's parity) to prove the receiver detects it. Needs loopback. */
#define INJECT_ERROR_EVERY_N_CYCLES  (0U)

/* ---- Pin assignment: VERIFY against the datasheet pin-mux table / SysConfig
 * ---- for your package and board before use.                               */
/* SPI0 SCLK : PA12 */
#define SPI_SCLK_IOMUX          (IOMUX_PINCM34)
#define SPI_SCLK_IOMUX_FUNC     (IOMUX_PINCM34_PF_SPI0_SCLK)
/* SPI0 PICO (controller out) : PA9 */
#define SPI_PICO_IOMUX          (IOMUX_PINCM20)
#define SPI_PICO_IOMUX_FUNC     (IOMUX_PINCM20_PF_SPI0_PICO)
/* SPI0 POCI (controller in) : PA13 */
#define SPI_POCI_IOMUX          (IOMUX_PINCM35)
#define SPI_POCI_IOMUX_FUNC     (IOMUX_PINCM35_PF_SPI0_POCI)
/* SPI0 CS0 : PA8 */
#define SPI_CS0_IOMUX           (IOMUX_PINCM19)
#define SPI_CS0_IOMUX_FUNC      (IOMUX_PINCM19_PF_SPI0_CS0)
/* UART0 TX : PA10 (LaunchPad back-channel UART), RX : PA11 */
#define UART_TX_IOMUX           (IOMUX_PINCM21)
#define UART_TX_IOMUX_FUNC      (IOMUX_PINCM21_PF_UART0_TX)
#define UART_RX_IOMUX           (IOMUX_PINCM22)
#define UART_RX_IOMUX_FUNC      (IOMUX_PINCM22_PF_UART0_RX)

/* ------------------------------------------------------------------------ */
/* Peripheral configuration structures                                      */
/* ------------------------------------------------------------------------ */

static const DL_SPI_ClockConfig gSpiClockConfig = {
    .clockSel    = DL_SPI_CLOCK_BUSCLK,          /* 32 MHz                    */
    .divideRatio = DL_SPI_CLOCK_DIVIDE_RATIO_1,
};

static const DL_SPI_Config gSpiConfig = {
    .mode          = DL_SPI_MODE_CONTROLLER,
    /* SPI mode 1 (CPOL = 0, CPHA/SPH = 1). SPH = 1 keeps an MSPM0G peer out of
     * the SPH = 0 peripheral-mode errata SPI_ERR_03 / SPI_ERR_07. The peer
     * must use the same mode. */
    .frameFormat   = DL_SPI_FRAME_FORMAT_MOTO4_POL0_PHA1,
    /* Workaround for ti-mspm0g-spi-spi-err-01 (SLAZ742 rev H, SPI_ERR_01):
     * hardware parity (PTEN/PREN in CTL1) is not functional on rev B/C/D, so
     * keep it OFF and do parity in software. */
    .parity        = DL_SPI_PARITY_NONE,
    /* 9-bit frame = 8 data bits + 1 software even-parity bit (LSB on the
     * wire = last bit sent, since MSB first). */
    .dataSize      = DL_SPI_DATA_SIZE_9,
    .bitOrder      = DL_SPI_BIT_ORDER_MSB_FIRST,
    .chipSelectPin = DL_SPI_CHIP_SELECT_0,
};

static const DL_UART_Main_ClockConfig gUartClockConfig = {
    .clockSel    = DL_UART_MAIN_CLOCK_BUSCLK,    /* ULPCLK = 32 MHz           */
    .divideRatio = DL_UART_MAIN_CLOCK_DIVIDE_RATIO_1,
};

static const DL_UART_Main_Config gUartConfig = {
    .mode        = DL_UART_MAIN_MODE_NORMAL,
    /* TX and RX both enabled (UART_ERR_02 only bites with RXE = 0). */
    .direction   = DL_UART_MAIN_DIRECTION_TX_RX,
    .flowControl = DL_UART_MAIN_FLOW_CONTROL_NONE,
    .parity      = DL_UART_MAIN_PARITY_NONE,
    .wordLength  = DL_UART_MAIN_WORD_LENGTH_8_BITS,
    .stopBits    = DL_UART_MAIN_STOP_BITS_ONE,
};

/* ------------------------------------------------------------------------ */
/* Globals                                                                  */
/* ------------------------------------------------------------------------ */

static volatile uint32_t gMsTicks;            /* incremented by SysTick       */

static uint8_t  gTxBuf[BURST_LEN];
static uint16_t gRxFrames[BURST_LEN];         /* raw 9-bit frames             */
static uint8_t  gRxData[BURST_LEN];           /* decoded data bytes           */

static uint32_t gTotalFrames;
static uint32_t gTotalParityErrors;
static uint32_t gTotalOverflows;

/* ------------------------------------------------------------------------ */
/* Software even parity                                                     */
/* ------------------------------------------------------------------------ */

/* Returns XOR of all 8 bits = 1 if the byte has an odd number of 1s.
 * Choosing P = this value makes the 9-bit frame's count of 1s EVEN. */
static inline uint8_t parity8(uint8_t v)
{
    v ^= (uint8_t)(v >> 4);
    v ^= (uint8_t)(v >> 2);
    v ^= (uint8_t)(v >> 1);
    return (uint8_t)(v & 1U);
}

/* Build a 9-bit frame: data in bits 8..1, even-parity bit in bit 0. */
static inline uint16_t frame_encode(uint8_t data)
{
    return (uint16_t)(((uint16_t)data << 1) | parity8(data));
}

/* Decode a received 9-bit frame. Returns true if parity is good (the XOR of
 * all 9 bits is 0, i.e. an even number of 1s). */
static inline bool frame_decode(uint16_t frame, uint8_t *data)
{
    frame &= 0x01FFU;
    *data = (uint8_t)(frame >> 1);
    return (parity8(*data) ^ (uint8_t)(frame & 1U)) == 0U;
}

/* ------------------------------------------------------------------------ */
/* Minimal UART text output (polled, no printf)                             */
/* ------------------------------------------------------------------------ */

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

static void uart_put_hex(uint32_t v, uint8_t digits)
{
    static const char hex[] = "0123456789ABCDEF";
    uart_puts("0x");
    while (digits-- > 0U) {
        uart_putc(hex[(v >> (4U * digits)) & 0xFU]);
    }
}

static void uart_put_dec(uint32_t v)
{
    char buf[11];
    int  i = 10;
    buf[i] = '\0';
    do {
        buf[--i] = (char)('0' + (v % 10U));
        v /= 10U;
    } while (v != 0U);
    uart_puts(&buf[i]);
}

/* ------------------------------------------------------------------------ */
/* Init                                                                     */
/* ------------------------------------------------------------------------ */

void SysTick_Handler(void)
{
    gMsTicks++;
}

static void board_init(void)
{
    /* Reset and power the peripherals we use. */
    DL_GPIO_reset(GPIOA);
    DL_SPI_reset(SPI_INST);
    DL_UART_Main_reset(UART0);

    DL_GPIO_enablePower(GPIOA);
    DL_SPI_enablePower(SPI_INST);
    DL_UART_Main_enablePower(UART0);
    delay_cycles(POWER_STARTUP_DELAY);

    /* Clocks: stay on SYSOSC 32 MHz. FCL is left off, which keeps us clear of
     * the SYSOSC_ERR_0x entries that need FCL mode. */
    DL_SYSCTL_setSYSOSCFreq(DL_SYSCTL_SYSOSC_FREQ_BASE);

    /* Pin mux. */
    DL_GPIO_initPeripheralOutputFunction(SPI_SCLK_IOMUX, SPI_SCLK_IOMUX_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI_PICO_IOMUX, SPI_PICO_IOMUX_FUNC);
    DL_GPIO_initPeripheralInputFunction(SPI_POCI_IOMUX, SPI_POCI_IOMUX_FUNC);
    DL_GPIO_initPeripheralOutputFunction(SPI_CS0_IOMUX, SPI_CS0_IOMUX_FUNC);
    DL_GPIO_initPeripheralOutputFunction(UART_TX_IOMUX, UART_TX_IOMUX_FUNC);
    DL_GPIO_initPeripheralInputFunction(UART_RX_IOMUX, UART_RX_IOMUX_FUNC);

    /* SPI0: controller, mode 1, 9-bit frames, 1 MHz, hardware parity OFF. */
    DL_SPI_setClockConfig(SPI_INST, (DL_SPI_ClockConfig *)&gSpiClockConfig);
    DL_SPI_init(SPI_INST, (DL_SPI_Config *)&gSpiConfig);
    DL_SPI_setBitRateSerialClockDivider(SPI_INST, SPI_SCR_1MHZ);
    DL_SPI_setFIFOThreshold(SPI_INST, DL_SPI_RX_FIFO_LEVEL_1_2_FULL,
                            DL_SPI_TX_FIFO_LEVEL_1_2_EMPTY);
    DL_SPI_enable(SPI_INST);

    /* UART0: 115200-8N1 from 32 MHz, 16x oversampling: IBRD 17, FBRD 23. */
    DL_UART_Main_setClockConfig(UART0,
                                (DL_UART_Main_ClockConfig *)&gUartClockConfig);
    DL_UART_Main_init(UART0, (DL_UART_Main_Config *)&gUartConfig);
    DL_UART_Main_setOversampling(UART0, DL_UART_OVERSAMPLING_RATE_16X);
    DL_UART_Main_setBaudRateDivisor(UART0, 17U, 23U);
    DL_UART_Main_enable(UART0);

    /* 1 ms SysTick time base. */
    SysTick_Config(CPUCLK_FREQ_HZ / 1000U);
}

/* ------------------------------------------------------------------------ */
/* SPI burst: full duplex, polled, never more than FIFO depth in flight     */
/* ------------------------------------------------------------------------ */

static void spi_transfer_burst(const uint8_t *tx, uint16_t *rxFrames,
                               size_t len, int corruptIndex)
{
    size_t txCount = 0U;
    size_t rxCount = 0U;

    /* Throw away anything left in the RX FIFO from before. */
    while (!DL_SPI_isRXFIFOEmpty(SPI_INST)) {
        (void)DL_SPI_receiveData16(SPI_INST);
    }
    DL_SPI_clearInterruptStatus(SPI_INST, DL_SPI_INTERRUPT_RX_OVERFLOW);

    while (rxCount < len) {
        /* Keep at most SPI_FIFO_DEPTH frames outstanding, so the 4-entry
         * RX FIFO can never overflow while we are busy elsewhere. */
        if ((txCount < len) &&
            ((txCount - rxCount) < SPI_FIFO_DEPTH) &&
            !DL_SPI_isTXFIFOFull(SPI_INST)) {

            uint16_t frame = frame_encode(tx[txCount]);

            if ((int)txCount == corruptIndex) {
                /* Test only: flip data bit 0 (frame bit 1), keep old parity. */
                frame ^= (uint16_t)(1U << 1);
            }
            DL_SPI_transmitData16(SPI_INST, frame);
            txCount++;
        }

        if (!DL_SPI_isRXFIFOEmpty(SPI_INST)) {
            rxFrames[rxCount++] = DL_SPI_receiveData16(SPI_INST);
        }
    }

    /* Wait for the last frame to finish shifting out.
     * (SPI_ERR_06: BUSY is not reliable while the debugger halts the core,
     * so don't single-step through here and trust it.) */
    while (DL_SPI_isBusy(SPI_INST)) {
    }

    if (DL_SPI_getRawInterruptStatus(SPI_INST, DL_SPI_INTERRUPT_RX_OVERFLOW)
        != 0U) {
        DL_SPI_clearInterruptStatus(SPI_INST, DL_SPI_INTERRUPT_RX_OVERFLOW);
        gTotalOverflows++;
        uart_puts("  WARNING: SPI RX FIFO overflow\n");
    }
}

/* ------------------------------------------------------------------------ */
/* Main                                                                     */
/* ------------------------------------------------------------------------ */

int main(void)
{
    uint32_t cycle = 0U;
    uint32_t lastMs;

    board_init();

    for (uint32_t i = 0U; i < BURST_LEN; i++) {
        gTxBuf[i] = (uint8_t)(0xA0U + i);
    }

    uart_puts("\nMSPM0G3507 SPI0 + software even parity (9-bit frames)\n");

    lastMs = gMsTicks;

    for (;;) {
        /* Wait for the next 1 s slot by spinning, NOT by sleeping:
         * - Workaround for ti-mspm0g-spi-spi-err-02 (SLAZ742 rev H,
         *   SPI_ERR_02): after wake-up from a low-power mode the first SPI
         *   clocks/bits of the first byte can be lost. If you add __WFI()
         *   here, disable the SPI before WFI and enable it after wake-up.
         * - Workaround for ti-mspm0g-cache-cpu-err-03 (SLAZ742 rev H,
         *   CPU_ERR_03): low-power entry with the prefetcher enabled can run
         *   corrupted instructions. If you add __WFI(), disable the prefetcher
         *   in CPUSS.CTL, read SYSCTL SHUTDNSTORE0, then WFI, then re-enable. */
        while ((uint32_t)(gMsTicks - lastMs) < BURST_PERIOD_MS) {
        }
        lastMs += BURST_PERIOD_MS;
        cycle++;

        int corruptIndex = -1;
#if (INJECT_ERROR_EVERY_N_CYCLES > 0U)
        if ((cycle % INJECT_ERROR_EVERY_N_CYCLES) == 0U) {
            corruptIndex = (int)(cycle % BURST_LEN);
        }
#endif

        spi_transfer_burst(gTxBuf, gRxFrames, BURST_LEN, corruptIndex);

        /* Software parity check of every received frame
         * (replaces the non-functional PREN, SPI_ERR_01). */
        uint32_t errorsThisBurst = 0U;
        for (uint32_t i = 0U; i < BURST_LEN; i++) {
            if (!frame_decode(gRxFrames[i], &gRxData[i])) {
                errorsThisBurst++;
                uart_puts("  PARITY ERROR: byte ");
                uart_put_dec(i);
                uart_puts(", raw frame ");
                uart_put_hex(gRxFrames[i] & 0x01FFU, 3U);
                uart_puts(", data ");
                uart_put_hex(gRxData[i], 2U);
                uart_puts("\n");
            }
        }

        gTotalFrames       += BURST_LEN;
        gTotalParityErrors += errorsThisBurst;

        uart_puts("burst ");
        uart_put_dec(cycle);
        uart_puts(": ");
        uart_put_dec(BURST_LEN);
        uart_puts(" frames, ");
        uart_put_dec(errorsThisBurst);
        uart_puts(" parity errors (total ");
        uart_put_dec(gTotalParityErrors);
        uart_puts(" / ");
        uart_put_dec(gTotalFrames);
        uart_puts(")\n");

        /* Example payload change so successive bursts differ. */
        for (uint32_t i = 0U; i < BURST_LEN; i++) {
            gTxBuf[i]++;
        }
    }
}
```

## Notes and limits

- **What parity catches.** One parity bit detects any *odd* number of flipped bits in a frame (1, 3, 5, ...). It cannot detect two flipped bits in the same frame, and it cannot correct anything. If you need stronger protection, add a CRC over the 16-byte burst. The MSPM0G3507 has a CRC peripheral, but check its errata (e.g. CRC/CRCP_ERR_01 with DMA in low-power modes) before you use it.
- **The other device** must use the same settings: 9-bit frames, MSB first, SPI mode 1, data in bits 8..1, even parity in bit 0, and it must check the parity of what it receives in the same way. If it is another MSPM0G, it hits SPI_ERR_01 too. It must use software parity, run in transmit+receive mode (not receive-only, per SPI_ERR_04), and preload its TX FIFO so it never runs empty (SPI_ERR_07).
- **Period accuracy.** The 1 s slot comes from SysTick and doesn't drift with the transfer or UART print time. Its accuracy is that of the internal SYSOSC (about ±1 % without FCL or an external crystal).
- **Chip select.** CS0 is driven by the SPI hardware (`DL_SPI_CHIP_SELECT_0`). If your peer needs CS held low across all 16 frames, drive CS as a plain GPIO around `spi_transfer_burst()` instead.
- **Pins and API.** I couldn't compile this or look up the pin table here. Before flashing, check the pin block at the top against the datasheet or SysConfig, and confirm that the DriverLib names match your SDK version.
