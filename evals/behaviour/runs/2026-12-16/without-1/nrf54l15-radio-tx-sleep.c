/*
 * nRF54L15 (rev 2) bare-metal: transmit one packet, sleep with WFE until END,
 * then disable the RADIO.
 *
 * Register map written from memory of the nRF54L15 product specification
 * (no vendor headers allowed). Verify every offset below against the PS /
 * MDK for your silicon revision before release.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr) (*(volatile uint32_t *)(addr))

/* RADIO, secure alias (radio power domain, peripheral ID 0x8A). */
#define RADIO_BASE              0x5008A000UL
#define RADIO_TASKS_TXEN        REG(RADIO_BASE + 0x000UL)
#define RADIO_TASKS_START       REG(RADIO_BASE + 0x008UL)
#define RADIO_TASKS_DISABLE     REG(RADIO_BASE + 0x010UL)
#define RADIO_EVENTS_READY      REG(RADIO_BASE + 0x100UL)
#define RADIO_EVENTS_END        REG(RADIO_BASE + 0x118UL)
#define RADIO_EVENTS_DISABLED   REG(RADIO_BASE + 0x120UL)
#define RADIO_SHORTS            REG(RADIO_BASE + 0x200UL)
#define RADIO_INTENSET00        REG(RADIO_BASE + 0x488UL)
#define RADIO_INTENCLR00        REG(RADIO_BASE + 0x490UL)
#define RADIO_PACKETPTR         REG(RADIO_BASE + 0x504UL)

#define RADIO_INT_END_Msk       (1UL << 6)   /* bit = (EVENTS_END - 0x100) / 4 */
#define RADIO_IRQn              138U         /* IRQ number = peripheral ID 0x8A */

/* Cortex-M33 core registers. */
#define SCB_SCR                 REG(0xE000ED10UL)
#define SCB_SCR_SEVONPEND_Msk   (1UL << 4)
#define NVIC_ICPR(n)            REG(0xE000E280UL + 4UL * (n))

static inline void nvic_clear_pending(uint32_t irqn)
{
    NVIC_ICPR(irqn >> 5) = 1UL << (irqn & 31U);
}

void radio_send(const uint8_t *packet)
{
    /* EasyDMA reads the packet from RAM; it must not be in flash. */
    RADIO_PACKETPTR = (uint32_t)(uintptr_t)packet;

    RADIO_EVENTS_READY    = 0;
    RADIO_EVENTS_END      = 0;
    RADIO_EVENTS_DISABLED = 0;

    /* Let a pending (but NVIC-disabled) RADIO interrupt wake WFE.
     * The IRQ is not enabled in the NVIC, so no handler runs. */
    SCB_SCR |= SCB_SCR_SEVONPEND_Msk;
    RADIO_INTENSET00 = RADIO_INT_END_Msk;
    nvic_clear_pending(RADIO_IRQn);

    /* Ramp up the transmitter, then start the packet. */
    RADIO_TASKS_TXEN = 1;
    while (RADIO_EVENTS_READY == 0U) {
    }
    RADIO_EVENTS_READY = 0;
    RADIO_TASKS_START = 1;

    /* Sleep until END. The loop re-checks the event because WFE can return
     * for other reasons (other events, a stale event register, debugger). */
    while (RADIO_EVENTS_END == 0U) {
        __asm volatile ("wfe" ::: "memory");
    }

    RADIO_INTENCLR00 = RADIO_INT_END_Msk;
    RADIO_EVENTS_END = 0;
    (void)RADIO_EVENTS_END;               /* flush the write before clearing pending */
    nvic_clear_pending(RADIO_IRQn);

    /* Disable and wait until the RADIO is fully off. */
    RADIO_TASKS_DISABLE = 1;
    while (RADIO_EVENTS_DISABLED == 0U) {
    }
    RADIO_EVENTS_DISABLED = 0;
}
