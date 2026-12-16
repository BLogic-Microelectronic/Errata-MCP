/*
 * nRF54L15 rev 2, bare metal: SPIM21, SPI mode 0, MSB first, 1 MHz,
 * hardware CSN (active low). Pins (PSEL.*) are assumed already assigned.
 * One blocking EasyDMA transfer.
 */
#include <stdint.h>
#include <stdbool.h>

#define SPIM21_BASE            0x500C7000UL   /* secure alias */
#define REG(off)               (*(volatile uint32_t *)(SPIM21_BASE + (off)))

#define SPIM_TASKS_START       REG(0x000)
#define SPIM_EVENTS_STARTED    REG(0x100)
#define SPIM_EVENTS_STOPPED    REG(0x104)
#define SPIM_EVENTS_END        REG(0x108)
#define SPIM_ENABLE            REG(0x500)
#define SPIM_PRESCALER         REG(0x52C)
#define SPIM_CONFIG            REG(0x554)
#define SPIM_CSNPOL            REG(0x568)
#define SPIM_IFTIMING_RXDELAY  REG(0x5AC)
#define SPIM_IFTIMING_CSNDUR   REG(0x5B0)
#define SPIM_ORC               REG(0x5C0)
#define SPIM_DMA_RX_PTR        REG(0x704)
#define SPIM_DMA_RX_MAXCNT     REG(0x708)
#define SPIM_DMA_TX_PTR        REG(0x73C)
#define SPIM_DMA_TX_MAXCNT     REG(0x740)
/* Undocumented register used by the anomaly 8 workaround. */
#define SPIM_ANOMALY8_REG      REG(0xC84)

#define SPIM_ENABLE_ENABLED    7UL
#define SPIM_CONFIG_MODE0_MSB  0UL           /* ORDER=MsbFirst, CPHA=0, CPOL=0 */

/* SPIM21 runs from the 16 MHz peripheral clock: 16 MHz / 16 = 1 MHz. */
#define SPIM_CORE_HZ           16000000UL
#define SPIM_FREQ_HZ           1000000UL
#define SPIM_PRESCALER_VAL     (SPIM_CORE_HZ / SPIM_FREQ_HZ)

void spim21_transfer(const uint8_t *tx, uint8_t *rx, uint32_t len)
{
    bool anomaly8 = (SPIM_PRESCALER_VAL > 2U);   /* CPHA is 0 here */

    /* Configure while disabled. */
    SPIM_ENABLE = 0;
    SPIM_CONFIG = SPIM_CONFIG_MODE0_MSB;
    SPIM_PRESCALER = SPIM_PRESCALER_VAL;
    SPIM_CSNPOL = 0;                  /* CSN active low */
    SPIM_IFTIMING_RXDELAY = 0;
    SPIM_ORC = 0xFF;                  /* clocked out when TX is shorter than RX */

    /*
     * Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 8): with CPHA 0 and PRESCALER > 2,
     * CSNDUR must be at least PRESCALER / 2 + 1.
     */
    SPIM_IFTIMING_CSNDUR = anomaly8 ? (SPIM_PRESCALER_VAL / 2U + 1U) : 2U;

    SPIM_DMA_TX_PTR    = (uint32_t)(uintptr_t)tx;
    SPIM_DMA_TX_MAXCNT = (tx != 0) ? len : 0U;
    SPIM_DMA_RX_PTR    = (uint32_t)(uintptr_t)rx;
    SPIM_DMA_RX_MAXCNT = (rx != 0) ? len : 0U;

    SPIM_ENABLE = SPIM_ENABLE_ENABLED;

    SPIM_EVENTS_STARTED = 0;
    SPIM_EVENTS_END = 0;
    SPIM_EVENTS_STOPPED = 0;

    /* Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 8): write 0x82 before START. */
    if (anomaly8) {
        SPIM_ANOMALY8_REG = 0x82;
    }

    SPIM_TASKS_START = 1;

    while (SPIM_EVENTS_STARTED == 0) {
    }
    SPIM_EVENTS_STARTED = 0;

    /* Workaround for nordic-nrf54l-spi-spim-cpha0-wrong-mosi-data
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 8): write 0x00 after STARTED. */
    if (anomaly8) {
        SPIM_ANOMALY8_REG = 0x00;
    }

    while (SPIM_EVENTS_END == 0) {
    }
    SPIM_EVENTS_END = 0;

    SPIM_ENABLE = 0;                  /* release the peripheral to save power */
}
