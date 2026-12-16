/*
 * nRF54L15 (rev 2) SPIM21: blocking EasyDMA transfer, SPI mode 0, MSB first,
 * 1 MHz, hardware CSN. Bare metal, no vendor headers. Pins (PSEL.*) are
 * assumed already configured.
 */
#include <stdint.h>
#include <stdbool.h>

/* SPIM21, secure alias (PERI power domain, 16 MHz peripheral clock). */
#define SPIM21_BASE             0x500C7000UL

#define REG(off)                (*(volatile uint32_t *)(SPIM21_BASE + (off)))

#define SPIM_TASKS_START        REG(0x000)
#define SPIM_TASKS_STOP         REG(0x004)
#define SPIM_EVENTS_STARTED     REG(0x100)
#define SPIM_EVENTS_STOPPED     REG(0x104)
#define SPIM_EVENTS_END         REG(0x108)
#define SPIM_ENABLE             REG(0x500)
#define SPIM_PRESCALER          REG(0x52C)
#define SPIM_CONFIG             REG(0x554)
#define SPIM_IFTIMING_CSNDUR    REG(0x5B0)
#define SPIM_DMA_RX_PTR         REG(0x704)
#define SPIM_DMA_RX_MAXCNT      REG(0x708)
#define SPIM_DMA_TX_PTR         REG(0x73C)
#define SPIM_DMA_TX_MAXCNT      REG(0x740)
#define SPIM_ANOMALY8_REG       REG(0xC84)  /* undocumented, see errata below */

#define SPIM_ENABLE_ENABLED     7UL
#define SPIM_CONFIG_MODE0_MSB   0UL         /* ORDER=MSB, CPHA=0, CPOL=0 */

/* SPIM21 core clock is 16 MHz: SCK = 16 MHz / PRESCALER. */
#define SPIM21_PRESCALER_1MHZ   16UL

void spim21_transfer(const uint8_t *tx, uint8_t *rx, uint32_t len)
{
    if (len == 0U) {
        return;
    }

    SPIM_ENABLE    = 0UL;
    SPIM_CONFIG    = SPIM_CONFIG_MODE0_MSB;
    SPIM_PRESCALER = SPIM21_PRESCALER_1MHZ;

    /* Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 8):
     * CPHA 0 with PRESCALER > 2 -> CSNDUR >= PRESCALER / 2 + 1. */
    SPIM_IFTIMING_CSNDUR = SPIM21_PRESCALER_1MHZ / 2UL + 1UL;

    SPIM_ENABLE = SPIM_ENABLE_ENABLED;

    SPIM_DMA_TX_PTR    = (uint32_t)(uintptr_t)tx;
    SPIM_DMA_TX_MAXCNT = (tx != 0) ? len : 0UL;
    SPIM_DMA_RX_PTR    = (uint32_t)(uintptr_t)rx;
    SPIM_DMA_RX_MAXCNT = (rx != 0) ? len : 0UL;

    SPIM_EVENTS_STARTED = 0UL;
    SPIM_EVENTS_END     = 0UL;
    SPIM_EVENTS_STOPPED = 0UL;

    /* Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 8):
     * write 0x82 at offset 0xC84 before START, 0x00 after STARTED. */
    SPIM_ANOMALY8_REG = 0x82UL;
    __asm__ volatile ("dsb" ::: "memory");

    SPIM_TASKS_START = 1UL;

    while (SPIM_EVENTS_STARTED == 0UL) {
    }
    SPIM_ANOMALY8_REG = 0x00UL;

    while (SPIM_EVENTS_END == 0UL) {
    }
    SPIM_EVENTS_END = 0UL;
    SPIM_EVENTS_STARTED = 0UL;

    SPIM_ENABLE = 0UL;
}
