/*
 * nRF54L15 rev 2, bare metal: SPIM21 blocking EasyDMA transfer.
 * SPI mode 0 (CPOL 0, CPHA 0), MSB first, 1 MHz, hardware CSN (active low).
 * Pins (PSEL.SCK/MOSI/MISO/CSN) are assumed to be assigned elsewhere.
 *
 * tx/rx must be in RAM (EasyDMA). tx == NULL sends ORC; rx == NULL discards.
 */
#include <stdint.h>
#include <stdbool.h>

#define SPIM21_BASE         0x500C7000UL  /* secure alias, PERI domain (16 MHz) */
#define REG(off)            (*(volatile uint32_t *)(SPIM21_BASE + (off)))

#define SPIM_TASKS_START    REG(0x000)
#define SPIM_TASKS_STOP     REG(0x004)
#define SPIM_EVENTS_STARTED REG(0x100)
#define SPIM_EVENTS_STOPPED REG(0x104)
#define SPIM_EVENTS_END     REG(0x108)
#define SPIM_SHORTS         REG(0x200)
#define SPIM_INTENCLR       REG(0x308)
#define SPIM_ENABLE         REG(0x500)
#define SPIM_PRESCALER      REG(0x52C)
#define SPIM_CONFIG         REG(0x554)
#define SPIM_IFTIMING_RXDELAY REG(0x560)
#define SPIM_IFTIMING_CSNDUR  REG(0x564)
#define SPIM_CSNPOL         REG(0x568)
#define SPIM_ORC            REG(0x5C0)
#define SPIM_DMA_RX_PTR     REG(0x704)
#define SPIM_DMA_RX_MAXCNT  REG(0x708)
#define SPIM_DMA_TX_PTR     REG(0x73C)
#define SPIM_DMA_TX_MAXCNT  REG(0x740)
#define SPIM_ANOMALY8_REG   REG(0xC84)   /* undocumented, see workaround below */

#define SPIM_ENABLE_ENABLED 7UL
#define SPIM_CORE_CLK_HZ    16000000UL
#define SPIM_FREQ_HZ        1000000UL
#define SPIM_PRESCALER_VAL  (SPIM_CORE_CLK_HZ / SPIM_FREQ_HZ)   /* 16 */

#define CONFIG_ORDER_MSB    (0UL << 0)
#define CONFIG_CPHA_LEADING (0UL << 1)
#define CONFIG_CPOL_HIGH0   (0UL << 2)

void spim21_transfer(const uint8_t *tx, uint8_t *rx, uint32_t len)
{
    if (len == 0U) {
        return;
    }

    SPIM_ENABLE    = 0UL;
    SPIM_INTENCLR  = 0xFFFFFFFFUL;          /* polled, no IRQs */
    SPIM_SHORTS    = 0UL;
    SPIM_PRESCALER = SPIM_PRESCALER_VAL;
    SPIM_CONFIG    = CONFIG_ORDER_MSB | CONFIG_CPHA_LEADING | CONFIG_CPOL_HIGH0;
    SPIM_CSNPOL    = 0UL;                    /* CSN active low */
    SPIM_ORC       = 0xFFUL;
    SPIM_IFTIMING_RXDELAY = 2UL;
    /* Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 8): CPHA 0 with PRESCALER > 2
     * needs CSNDUR >= PRESCALER / 2 + 1. */
    SPIM_IFTIMING_CSNDUR = (SPIM_PRESCALER_VAL / 2UL) + 1UL;

    SPIM_DMA_TX_PTR    = (uint32_t)(uintptr_t)tx;
    SPIM_DMA_TX_MAXCNT = (tx != 0) ? len : 0UL;
    SPIM_DMA_RX_PTR    = (uint32_t)(uintptr_t)rx;
    SPIM_DMA_RX_MAXCNT = (rx != 0) ? len : 0UL;

    SPIM_ENABLE = SPIM_ENABLE_ENABLED;

    SPIM_EVENTS_STARTED = 0UL;
    SPIM_EVENTS_STOPPED = 0UL;
    SPIM_EVENTS_END     = 0UL;

    /* Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 8): 0x82 at offset 0xC84 before
     * START, cleared to 0x00 once STARTED has fired. */
    SPIM_ANOMALY8_REG = 0x82UL;
    SPIM_TASKS_START  = 1UL;
    while (SPIM_EVENTS_STARTED == 0UL) {
    }
    SPIM_ANOMALY8_REG = 0x00UL;

    while (SPIM_EVENTS_END == 0UL) {
    }
    SPIM_EVENTS_END     = 0UL;
    SPIM_EVENTS_STARTED = 0UL;

    SPIM_ENABLE = 0UL;                       /* release pins, save power */
}
