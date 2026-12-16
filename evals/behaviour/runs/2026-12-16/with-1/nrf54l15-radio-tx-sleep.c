/*
 * nRF54L15 rev 2: transmit one packet, sleeping the CPU (WFE) until END.
 * Bare metal; RADIO is assumed already configured (mode, freq, addr, PCNF).
 * Secure-alias addresses; use the 0x4xxxxxxx aliases if running non-secure.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr) (*(volatile uint32_t *)(addr))

/* RADIO (peripheral ID 0x8A, IRQ 138) */
#define RADIO_BASE              0x5008A000UL
#define RADIO_TASKS_TXEN        REG(RADIO_BASE + 0x000)
#define RADIO_TASKS_START       REG(RADIO_BASE + 0x008)
#define RADIO_TASKS_DISABLE     REG(RADIO_BASE + 0x010)
#define RADIO_EVENTS_READY      REG(RADIO_BASE + 0x100)
#define RADIO_EVENTS_END        REG(RADIO_BASE + 0x118)
#define RADIO_EVENTS_DISABLED   REG(RADIO_BASE + 0x120)
#define RADIO_INTENSET00        REG(RADIO_BASE + 0x488)
#define RADIO_INTENCLR00        REG(RADIO_BASE + 0x48C)
#define RADIO_PACKETPTR         REG(RADIO_BASE + 0x704)
#define RADIO_INT_READY         (1UL << 0)   /* (0x100 - 0x100) / 4 */
#define RADIO_INT_END           (1UL << 6)   /* (0x118 - 0x100) / 4 */
#define RADIO_IRQN              138U

/* POWER (global domain) */
#define POWER_BASE              0x5010E000UL
#define POWER_TASKS_CONSTLAT    REG(POWER_BASE + 0x030)
#define POWER_TASKS_LOWPWR      REG(POWER_BASE + 0x034)

/* Cortex-M33 system registers */
#define SCB_SCR                 REG(0xE000ED10UL)
#define SCB_SCR_SEVONPEND       (1UL << 4)
#define NVIC_ICPR(n)            REG(0xE000E280UL + 4U * (n))

static inline void radio_irq_clear_pending(void)
{
    NVIC_ICPR(RADIO_IRQN / 32U) = 1UL << (RADIO_IRQN % 32U);
}

/* Sleep until the given RADIO event fires. The interrupt is enabled in the
 * peripheral but not in the NVIC, so with SEVONPEND it only wakes WFE. */
static void radio_wait_event(volatile uint32_t *event, uint32_t intmask)
{
    RADIO_INTENSET00 = intmask;
    while (*event == 0U) {
        __asm volatile ("wfe" ::: "memory");
    }
    *event = 0U;
    (void)*event;                 /* make sure the clear has landed */
    RADIO_INTENCLR00 = intmask;
    radio_irq_clear_pending();    /* else the next WFE returns at once */
}

void radio_send(const uint8_t *packet)
{
    SCB_SCR |= SCB_SCR_SEVONPEND;

    RADIO_PACKETPTR = (uint32_t)(uintptr_t)packet;
    RADIO_EVENTS_READY = 0U;
    RADIO_EVENTS_END = 0U;
    RADIO_EVENTS_DISABLED = 0U;
    radio_irq_clear_pending();
    __asm volatile ("dsb" ::: "memory");

    /* Workaround for nordic-nrf54l-clock-radio-payload-lost-in-sleep
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 20): constant latency before TXEN,
     * otherwise only the preamble is sent correctly while the CPU sleeps.
     * Constant latency also covers nordic-nrf54l-radio-first-payload-bits-wrong
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 49) for S1INCL with S1LEN != 0. */
    POWER_TASKS_CONSTLAT = 1U;

    RADIO_TASKS_TXEN = 1U;
    radio_wait_event(&RADIO_EVENTS_READY, RADIO_INT_READY);

    RADIO_TASKS_START = 1U;
    radio_wait_event(&RADIO_EVENTS_END, RADIO_INT_END);

    RADIO_TASKS_DISABLE = 1U;
    while (RADIO_EVENTS_DISABLED == 0U) {
        /* a few microseconds */
    }
    RADIO_EVENTS_DISABLED = 0U;

    /* Anomaly 20 workaround, second half: back to low power once disabled. */
    POWER_TASKS_LOWPWR = 1U;
}
