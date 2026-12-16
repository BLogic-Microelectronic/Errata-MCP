/* nRF54L15 rev 2, bare metal: transmit one packet, sleep with WFE until END. */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr) (*(volatile uint32_t *)(addr))

/* RADIO (secure, peripheral ID 0x8A) */
#define RADIO_BASE            0x5008A000UL
#define RADIO_TASKS_TXEN      REG(RADIO_BASE + 0x000)
#define RADIO_TASKS_START     REG(RADIO_BASE + 0x008)
#define RADIO_TASKS_DISABLE   REG(RADIO_BASE + 0x010)
#define RADIO_EVENTS_READY    REG(RADIO_BASE + 0x100)
#define RADIO_EVENTS_END      REG(RADIO_BASE + 0x118)
#define RADIO_EVENTS_DISABLED REG(RADIO_BASE + 0x120)
#define RADIO_INTENSET00      REG(RADIO_BASE + 0x488)
#define RADIO_INTENCLR00      REG(RADIO_BASE + 0x490)
#define RADIO_PACKETPTR       REG(RADIO_BASE + 0x704)
#define RADIO_INT_END_MSK     (1UL << 6)   /* EVENTS_END index (0x118 - 0x100) / 4 */
#define RADIO_IRQN            138U         /* = peripheral ID 0x8A */

/* POWER (secure) */
#define POWER_BASE            0x5010E000UL
#define POWER_TASKS_CONSTLAT  REG(POWER_BASE + 0x030)
#define POWER_TASKS_LOWPWR    REG(POWER_BASE + 0x034)

/* Cortex-M33 system control */
#define SCB_SCR               REG(0xE000ED10UL)
#define SCB_SCR_SEVONPEND     (1UL << 4)
#define NVIC_ICPR(n)          REG(0xE000E280UL + 4U * ((n) / 32U))

void radio_send(const uint8_t *packet)
{
    /* Workaround for nordic-nrf54l-clock-radio-payload-lost-in-sleep
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 20): CONSTLAT before TXEN, LOWPWR after disable.
     * Constant latency is also the documented alternative workaround for
     * nordic-nrf54l-radio-first-payload-bits-wrong (nRF54L15-Rev2-Errata v1.1, Anomaly 49)
     * when PCNF0.S1INCL=1 and 0 < S1LEN <= 4. If S1LEN is 0 with S1INCL=1, the caller
     * must make S1 equal to the packet's first byte (packet format is configured elsewhere). */
    POWER_TASKS_CONSTLAT = 1;

    RADIO_PACKETPTR = (uint32_t)(uintptr_t)packet;

    RADIO_EVENTS_READY    = 0;
    RADIO_EVENTS_END      = 0;
    RADIO_EVENTS_DISABLED = 0;

    /* END sets the IRQ pending (NVIC line left disabled); SEVONPEND turns that into a WFE wake-up. */
    RADIO_INTENSET00 = RADIO_INT_END_MSK;
    SCB_SCR |= SCB_SCR_SEVONPEND;

    RADIO_TASKS_TXEN = 1;
    while (RADIO_EVENTS_READY == 0U) {
        /* TX ramp-up, tens of microseconds */
    }
    RADIO_EVENTS_READY = 0;
    __asm volatile ("dsb" ::: "memory");
    RADIO_TASKS_START = 1;

    while (RADIO_EVENTS_END == 0U) {
        __asm volatile ("wfe" ::: "memory");
    }

    RADIO_INTENCLR00 = RADIO_INT_END_MSK;
    RADIO_EVENTS_END = 0;
    (void)RADIO_EVENTS_END;                       /* flush the write before clearing pending */
    NVIC_ICPR(RADIO_IRQN) = 1UL << (RADIO_IRQN % 32U);

    RADIO_TASKS_DISABLE = 1;
    while (RADIO_EVENTS_DISABLED == 0U) {
    }
    RADIO_EVENTS_DISABLED = 0;

    /* Second half of the Anomaly 20 workaround: back to low-power mode once RADIO is disabled. */
    POWER_TASKS_LOWPWR = 1;
}
