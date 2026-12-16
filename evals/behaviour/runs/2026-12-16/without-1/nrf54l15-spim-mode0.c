/* nRF54L15 (rev 2) SPIM21: SPI mode 0, MSB first, 1 MHz, hardware CSN,
 * one blocking EasyDMA transfer. Bare metal, no vendor headers.
 * Pins (PSEL.SCK/MOSI/MISO/CSN) are assumed to be configured already. */
#include <stdint.h>
#include <stdbool.h>

#define SPIM21_BASE        0x500C7000UL   /* secure alias; non-secure: 0x400C7000 */
#define REG(off)           (*(volatile uint32_t *)(SPIM21_BASE + (off)))

#define SPIM_TASKS_START   REG(0x000)
#define SPIM_TASKS_STOP    REG(0x004)
#define SPIM_EVENTS_STOPPED REG(0x104)
#define SPIM_EVENTS_END    REG(0x108)
#define SPIM_SHORTS        REG(0x200)
#define SPIM_INTENCLR      REG(0x308)
#define SPIM_ENABLE        REG(0x500)
#define SPIM_PRESCALER     REG(0x52C)
#define SPIM_CONFIG        REG(0x554)
#define SPIM_CSNPOL        REG(0x568)
#define SPIM_ORC           REG(0x5C0)
#define SPIM_RX_PTR        REG(0x704)
#define SPIM_RX_MAXCNT     REG(0x708)
#define SPIM_TX_PTR        REG(0x73C)
#define SPIM_TX_MAXCNT     REG(0x740)

#define SPIM_ENABLE_ENABLED   7UL
#define SPIM_ENABLE_DISABLED  0UL
/* CONFIG: bit0 ORDER (0 = MSB first), bit1 CPHA, bit2 CPOL -> mode 0 = 0 */
#define SPIM_CONFIG_MODE0_MSB 0UL
/* SPIM21 runs from the 16 MHz PERI clock: SCK = 16 MHz / DIVISOR */
#define SPIM_PRESCALER_1MHZ   16UL
#define SPIM_MAXCNT_MAX       0xFFFFUL

static inline void dmb(void) { __asm volatile ("dmb" ::: "memory"); }

void spim21_transfer(const uint8_t *tx, uint8_t *rx, uint32_t len)
{
    if (len == 0U || len > SPIM_MAXCNT_MAX || (tx == 0 && rx == 0)) {
        return;
    }

    /* Configure while disabled. */
    SPIM_ENABLE    = SPIM_ENABLE_DISABLED;
    SPIM_INTENCLR  = 0xFFFFFFFFUL;       /* polled operation */
    SPIM_SHORTS    = 0U;
    SPIM_CONFIG    = SPIM_CONFIG_MODE0_MSB;
    SPIM_PRESCALER = SPIM_PRESCALER_1MHZ;
    SPIM_CSNPOL    = 0U;                 /* CSN active low */
    SPIM_ORC       = 0xFFU;              /* byte clocked out when TX runs short */
    SPIM_ENABLE    = SPIM_ENABLE_ENABLED;

    /* EasyDMA buffers must be in RAM; a NULL side gets a zero-length buffer. */
    SPIM_TX_PTR    = (uint32_t)(uintptr_t)tx;
    SPIM_TX_MAXCNT = (tx != 0) ? len : 0U;
    SPIM_RX_PTR    = (uint32_t)(uintptr_t)rx;
    SPIM_RX_MAXCNT = (rx != 0) ? len : 0U;

    SPIM_EVENTS_END     = 0U;
    SPIM_EVENTS_STOPPED = 0U;
    dmb();                               /* TX data visible before DMA starts */

    SPIM_TASKS_START = 1U;
    while (SPIM_EVENTS_END == 0U) {
    }
    SPIM_EVENTS_END = 0U;
    dmb();                               /* RX data read only after DMA done */

    /* Leave the peripheral idle and powered down between transfers. */
    SPIM_TASKS_STOP = 1U;
    while (SPIM_EVENTS_STOPPED == 0U) {
    }
    SPIM_EVENTS_STOPPED = 0U;
    SPIM_ENABLE = SPIM_ENABLE_DISABLED;
}
