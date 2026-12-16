/*
 * nRF54L15 (rev 2) bare-metal: transmit one packet with the CPU asleep (WFE).
 * The RADIO is assumed to be configured already (mode, frequency, addresses,
 * packet format) and idle (DISABLED) on entry.
 *
 * Register addresses are for the secure mapping; offsets per the nRF54L15
 * product specification.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr) (*(volatile uint32_t *)(addr))

/* RADIO (secure) */
#define RADIO_BASE           0x5008A000UL
#define RADIO_TASKS_TXEN     REG(RADIO_BASE + 0x000)
#define RADIO_TASKS_START    REG(RADIO_BASE + 0x008)
#define RADIO_TASKS_DISABLE  REG(RADIO_BASE + 0x010)
#define RADIO_EVENTS_READY   REG(RADIO_BASE + 0x100)
#define RADIO_EVENTS_END     REG(RADIO_BASE + 0x118)
#define RADIO_EVENTS_DISABLED REG(RADIO_BASE + 0x120)
#define RADIO_INTENSET00     REG(RADIO_BASE + 0x488)
#define RADIO_INTENCLR00     REG(RADIO_BASE + 0x490)
#define RADIO_PACKETPTR      REG(RADIO_BASE + 0x704)
#define RADIO_INT_END        (1UL << 6)   /* bit index = (0x118 - 0x100) / 4 */
#define RADIO_IRQn           138U         /* peripheral ID 0x8A */

/* POWER (secure) */
#define POWER_BASE           0x5010E000UL
#define POWER_TASKS_CONSTLAT REG(POWER_BASE + 0x030)
#define POWER_TASKS_LOWPWR   REG(POWER_BASE + 0x034)

/* Cortex-M33 system registers */
#define SCB_SCR              REG(0xE000ED10UL)
#define SCB_SCR_SEVONPEND    (1UL << 4)
#define NVIC_ISER(n)         REG(0xE000E100UL + 4U * (n))
#define NVIC_ICER(n)         REG(0xE000E180UL + 4U * (n))
#define NVIC_ICPR(n)         REG(0xE000E280UL + 4U * (n))
#define RADIO_IRQ_REG        (RADIO_IRQn / 32U)
#define RADIO_IRQ_BIT        (1UL << (RADIO_IRQn % 32U))

static inline void dsb(void) { __asm volatile ("dsb 0xF" ::: "memory"); }
static inline void wfe(void) { __asm volatile ("wfe" ::: "memory"); }

void radio_send(const uint8_t *packet)
{
    /* Keep the RADIO interrupt out of the NVIC while we sleep on its pending
     * bit; restore the caller's enable state afterwards. */
    const bool irq_was_enabled = (NVIC_ISER(RADIO_IRQ_REG) & RADIO_IRQ_BIT) != 0U;
    NVIC_ICER(RADIO_IRQ_REG) = RADIO_IRQ_BIT;

    RADIO_PACKETPTR = (uint32_t)(uintptr_t)packet;

    RADIO_EVENTS_READY = 0U;
    RADIO_EVENTS_END = 0U;
    RADIO_EVENTS_DISABLED = 0U;

    /* END raises the (NVIC-disabled) RADIO IRQ pending bit, which with
     * SEVONPEND generates a wake-up event for WFE. */
    RADIO_INTENSET00 = RADIO_INT_END;
    NVIC_ICPR(RADIO_IRQ_REG) = RADIO_IRQ_BIT;
    SCB_SCR |= SCB_SCR_SEVONPEND;

    // Workaround for nordic-nrf54l-clock-radio-payload-lost-in-sleep
    // (nRF54L15-Rev2-Errata v1.1, Anomaly 20): constant latency before TXEN.
    // This also covers nordic-nrf54l-radio-first-payload-bits-wrong
    // (nRF54L15-Rev2-Errata v1.1, Anomaly 49) for S1LEN != 0; with S1LEN 0 and
    // S1INCL set, the packet's S1 must equal its first byte (packet format).
    POWER_TASKS_CONSTLAT = 1U;

    dsb();                       /* PACKETPTR and event clears land before TXEN */
    RADIO_TASKS_TXEN = 1U;
    while (RADIO_EVENTS_READY == 0U) {
        /* TX ramp-up, tens of microseconds */
    }
    RADIO_EVENTS_READY = 0U;
    RADIO_TASKS_START = 1U;

    while (RADIO_EVENTS_END == 0U) {
        wfe();
    }

    /* Tear down wake-up source and stale pending state. */
    RADIO_INTENCLR00 = RADIO_INT_END;
    RADIO_EVENTS_END = 0U;
    (void)RADIO_EVENTS_END;      /* read back so the clear lands before ICPR */
    NVIC_ICPR(RADIO_IRQ_REG) = RADIO_IRQ_BIT;

    RADIO_TASKS_DISABLE = 1U;
    while (RADIO_EVENTS_DISABLED == 0U) {
    }
    RADIO_EVENTS_DISABLED = 0U;

    // Workaround for nordic-nrf54l-clock-radio-payload-lost-in-sleep
    // (nRF54L15-Rev2-Errata v1.1, Anomaly 20): back to low power once disabled.
    POWER_TASKS_LOWPWR = 1U;

    if (irq_was_enabled) {
        NVIC_ISER(RADIO_IRQ_REG) = RADIO_IRQ_BIT;
    }
}
