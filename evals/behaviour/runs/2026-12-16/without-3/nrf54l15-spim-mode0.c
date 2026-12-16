/* nRF54L15 rev 2, bare metal: SPIM21, SPI mode 0, MSB first, 1 MHz, hardware CSN.
 * PSEL.SCK/MOSI/MISO/CSN are assumed to be configured already (CSN active low, reset default).
 * tx/rx must point to RAM (EasyDMA cannot read flash). */
#include <stdint.h>
#include <stdbool.h>

#define SPIM21_BASE            0x500C7000UL   /* secure alias; non-secure: 0x400C7000 */
#define REG(off)               (*(volatile uint32_t *)(SPIM21_BASE + (off)))

#define SPIM_TASKS_START       REG(0x010)
#define SPIM_TASKS_STOP        REG(0x014)
#define SPIM_EVENTS_STOPPED    REG(0x104)
#define SPIM_EVENTS_END        REG(0x110)
#define SPIM_EVENTS_STARTED    REG(0x118)
#define SPIM_SHORTS            REG(0x200)
#define SPIM_INTEN             REG(0x300)
#define SPIM_ENABLE            REG(0x500)
#define SPIM_PRESCALER         REG(0x52C)
#define SPIM_CONFIG            REG(0x554)
#define SPIM_DMA_RX_PTR        REG(0x704)
#define SPIM_DMA_RX_MAXCNT     REG(0x708)
#define SPIM_DMA_TX_PTR        REG(0x73C)
#define SPIM_DMA_TX_MAXCNT     REG(0x740)

#define SPIM_ENABLE_DISABLED   0UL
#define SPIM_ENABLE_ENABLED    7UL
#define SPIM_CONFIG_MODE0_MSB  0UL           /* ORDER=0 (MSB), CPHA=0, CPOL=0 */
#define SPIM_PRESCALER_1MHZ    16UL          /* SPIM2x core clock 16 MHz / 16 = 1 MHz */
#define SPIM_MAXCNT_MAX        0xFFFFUL

static inline void dmb(void) { __asm volatile ("dmb" ::: "memory"); }

void spim21_transfer(const uint8_t *tx, uint8_t *rx, uint32_t len)
{
    if (len == 0U || len > SPIM_MAXCNT_MAX) {
        return;
    }

    /* Configure while disabled. */
    SPIM_ENABLE    = SPIM_ENABLE_DISABLED;
    SPIM_INTEN     = 0U;                     /* polled, no IRQ */
    SPIM_SHORTS    = 0U;
    SPIM_CONFIG    = SPIM_CONFIG_MODE0_MSB;
    SPIM_PRESCALER = SPIM_PRESCALER_1MHZ;
    SPIM_ENABLE    = SPIM_ENABLE_ENABLED;

    SPIM_DMA_TX_PTR    = (uint32_t)(uintptr_t)tx;
    SPIM_DMA_TX_MAXCNT = (tx != 0) ? len : 0U;   /* no TX buffer: clock out ORC */
    SPIM_DMA_RX_PTR    = (uint32_t)(uintptr_t)rx;
    SPIM_DMA_RX_MAXCNT = (rx != 0) ? len : 0U;   /* no RX buffer: discard */

    SPIM_EVENTS_STARTED = 0U;
    SPIM_EVENTS_END     = 0U;
    SPIM_EVENTS_STOPPED = 0U;

    dmb();                                   /* tx buffer visible to EasyDMA before start */
    SPIM_TASKS_START = 1U;
    while (SPIM_EVENTS_END == 0U) { }        /* both buffers done, CSN deasserted */
    SPIM_EVENTS_END = 0U;

    /* Stop and disable to release the peripheral's clock request. */
    SPIM_TASKS_STOP = 1U;
    while (SPIM_EVENTS_STOPPED == 0U) { }
    SPIM_EVENTS_STOPPED = 0U;
    SPIM_ENABLE = SPIM_ENABLE_DISABLED;
    dmb();                                   /* rx data visible to the CPU */
}
