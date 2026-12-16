/*
 * nRF54L15 (rev 2) bare-metal RADIO transmit with WFE sleep.
 *
 * Assumes the RADIO is already configured (mode, frequency, addresses,
 * packet format) and that no RADIO interrupt is enabled in the NVIC.
 * The packet buffer must be in RAM reachable by the RADIO EasyDMA.
 */
#include <stdint.h>
#include <stdbool.h>

/* RADIO (secure alias; non-secure alias is 0x4008A000). */
#define RADIO_BASE              0x5008A000UL
#define RADIO_REG(off)          (*(volatile uint32_t *)(RADIO_BASE + (off)))

#define RADIO_TASKS_TXEN        RADIO_REG(0x000)
#define RADIO_TASKS_START       RADIO_REG(0x008)
#define RADIO_TASKS_DISABLE     RADIO_REG(0x010)

#define EV_READY_OFF            0x100u
#define EV_END_OFF              0x118u
#define EV_DISABLED_OFF         0x120u
#define RADIO_EVENTS_READY      RADIO_REG(EV_READY_OFF)
#define RADIO_EVENTS_END        RADIO_REG(EV_END_OFF)
#define RADIO_EVENTS_DISABLED   RADIO_REG(EV_DISABLED_OFF)

#define RADIO_INTENSET00        RADIO_REG(0x488)
#define RADIO_INTENCLR00        RADIO_REG(0x48C)
#define RADIO_PACKETPTR         RADIO_REG(0x704)

/* Interrupt-enable bit n corresponds to event register 0x100 + 4n. */
#define EV_BIT(off)             (1UL << (((off) - 0x100u) / 4u))
#define RADIO_INT_MASK          (EV_BIT(EV_READY_OFF) | EV_BIT(EV_END_OFF) | \
                                 EV_BIT(EV_DISABLED_OFF))

/* RADIO IRQ number = peripheral ID (address bits 19:12) = 0x8A. */
#define RADIO_IRQN              138u

/* Cortex-M33 system registers. */
#define SCB_SCR                 (*(volatile uint32_t *)0xE000ED10UL)
#define SCB_SCR_SEVONPEND       (1UL << 4)
#define NVIC_ICPR(n)            (*(volatile uint32_t *)(0xE000E280UL + 4u * (n)))

static inline void radio_clear_nvic_pending(void)
{
    NVIC_ICPR(RADIO_IRQN / 32u) = 1UL << (RADIO_IRQN % 32u);
}

/* Sleep until the given event register is set, then clear it. */
static void wait_event(volatile uint32_t *event)
{
    while (*event == 0u) {
        __asm volatile ("wfe" ::: "memory");
    }
    *event = 0u;
    (void)*event;               /* make sure the clear has taken effect */
    radio_clear_nvic_pending();
}

void radio_send(const uint8_t *packet)
{
    uint32_t scr = SCB_SCR;

    RADIO_PACKETPTR = (uint32_t)(uintptr_t)packet;

    RADIO_EVENTS_READY = 0u;
    RADIO_EVENTS_END = 0u;
    RADIO_EVENTS_DISABLED = 0u;
    (void)RADIO_EVENTS_DISABLED;

    /* Peripheral interrupt pends the (disabled) NVIC line; SEVONPEND turns
     * that into a WFE wake-up without running an ISR. */
    radio_clear_nvic_pending();
    RADIO_INTENSET00 = RADIO_INT_MASK;
    SCB_SCR = scr | SCB_SCR_SEVONPEND;

    /* Packet must be visible to EasyDMA before the task is triggered. */
    __asm volatile ("dsb" ::: "memory");

    RADIO_TASKS_TXEN = 1u;
    wait_event(&RADIO_EVENTS_READY);

    RADIO_TASKS_START = 1u;
    wait_event(&RADIO_EVENTS_END);

    RADIO_TASKS_DISABLE = 1u;
    wait_event(&RADIO_EVENTS_DISABLED);

    RADIO_INTENCLR00 = RADIO_INT_MASK;
    SCB_SCR = scr;
    radio_clear_nvic_pending();
}
