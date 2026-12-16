/*
 * nRF54L15 (rev 2) bare-metal SPIM21 blocking EasyDMA transfer.
 * SPI mode 0, MSB first, 1 MHz, hardware CSN (active low).
 * PSEL registers (SCK/MOSI/MISO/CSN) are assumed already configured,
 * and the GPIOs set up (SCK/MOSI/CSN outputs, CSN idle high).
 */
#include <stdint.h>
#include <stdbool.h>

#define SPIM21_BASE            0x500C7000UL   /* secure alias, PERI domain */
#define REG(off)               (*(volatile uint32_t *)(SPIM21_BASE + (off)))

#define SPIM_TASKS_START       REG(0x010)
#define SPIM_TASKS_STOP        REG(0x014)
#define SPIM_EVENTS_STOPPED    REG(0x104)
#define SPIM_EVENTS_END        REG(0x108)
#define SPIM_SHORTS            REG(0x200)
#define SPIM_INTENCLR          REG(0x308)
#define SPIM_ENABLE            REG(0x500)
#define SPIM_PRESCALER         REG(0x52C)
#define SPIM_CONFIG            REG(0x554)
#define SPIM_CSNPOL            REG(0x568)
#define SPIM_ORC               REG(0x5C0)
#define SPIM_DMA_RX_PTR        REG(0x704)
#define SPIM_DMA_RX_MAXCNT     REG(0x708)
#define SPIM_DMA_RX_LIST       REG(0x710)
#define SPIM_DMA_TX_PTR        REG(0x73C)
#define SPIM_DMA_TX_MAXCNT     REG(0x740)
#define SPIM_DMA_TX_LIST       REG(0x748)

#define SPIM_ENABLE_DISABLED   0UL
#define SPIM_ENABLE_ENABLED    7UL
#define SPIM_CONFIG_MODE0_MSB  0UL     /* ORDER=0 MSB, CPHA=0, CPOL=0 */
#define SPIM_CSNPOL_LOW        0UL
#define SPIM21_CORE_CLK_HZ     16000000UL  /* PERI-domain SPIM core clock */
#define SPIM_FREQ_HZ           1000000UL
#define SPIM_MAXCNT_MAX        0xFFFFUL

void spim21_transfer(const uint8_t *tx, uint8_t *rx, uint32_t len)
{
    if (len == 0U || len > SPIM_MAXCNT_MAX)
        return;   /* one CSN-framed transaction must fit one DMA job */

    SPIM_ENABLE    = SPIM_ENABLE_DISABLED;
    SPIM_INTENCLR  = 0xFFFFFFFFUL;          /* polled operation */
    SPIM_SHORTS    = 0U;
    SPIM_CONFIG    = SPIM_CONFIG_MODE0_MSB;
    SPIM_PRESCALER = SPIM21_CORE_CLK_HZ / SPIM_FREQ_HZ;   /* 16 -> 1 MHz */
    SPIM_CSNPOL    = SPIM_CSNPOL_LOW;
    SPIM_ORC       = 0xFFU;                 /* sent when rx longer than tx */

    /* EasyDMA buffers must be in RAM. */
    SPIM_DMA_TX_LIST   = 0U;
    SPIM_DMA_RX_LIST   = 0U;
    SPIM_DMA_TX_PTR    = (uint32_t)(uintptr_t)tx;
    SPIM_DMA_TX_MAXCNT = (tx != 0) ? len : 0U;
    SPIM_DMA_RX_PTR    = (uint32_t)(uintptr_t)rx;
    SPIM_DMA_RX_MAXCNT = (rx != 0) ? len : 0U;

    SPIM_ENABLE = SPIM_ENABLE_ENABLED;

    SPIM_EVENTS_END = 0U;
    (void)SPIM_EVENTS_END;                  /* ensure clear is posted */
    __asm__ volatile ("dsb" ::: "memory");  /* buffers written before DMA */

    SPIM_TASKS_START = 1U;
    while (SPIM_EVENTS_END == 0U) {
    }
    SPIM_EVENTS_END = 0U;
    __asm__ volatile ("dsb" ::: "memory");  /* rx data visible to CPU */

    /* Stop and disable to release the bus and save power. */
    SPIM_EVENTS_STOPPED = 0U;
    SPIM_TASKS_STOP = 1U;
    while (SPIM_EVENTS_STOPPED == 0U) {
    }
    SPIM_EVENTS_STOPPED = 0U;
    SPIM_ENABLE = SPIM_ENABLE_DISABLED;
}
