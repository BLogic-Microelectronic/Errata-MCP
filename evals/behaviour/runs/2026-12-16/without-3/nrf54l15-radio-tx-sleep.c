/* nRF54L15 rev 2, bare metal: transmit one packet, sleep with WFE until END. */
#include <stdint.h>
#include <stdbool.h>

#define REG(a)                (*(volatile uint32_t *)(a))

/* RADIO, secure alias (peripheral ID 138) */
#define RADIO_BASE            0x5008A000UL
#define RADIO_TASKS_TXEN      REG(RADIO_BASE + 0x000)
#define RADIO_TASKS_DISABLE   REG(RADIO_BASE + 0x010)
#define RADIO_EVENTS_READY    REG(RADIO_BASE + 0x100)
#define RADIO_EVENTS_END      REG(RADIO_BASE + 0x118)
#define RADIO_EVENTS_DISABLED REG(RADIO_BASE + 0x120)
#define RADIO_SHORTS          REG(RADIO_BASE + 0x200)
#define RADIO_INTENSET00      REG(RADIO_BASE + 0x488)
#define RADIO_INTENCLR00      REG(RADIO_BASE + 0x490)
#define RADIO_PACKETPTR       REG(RADIO_BASE + 0x704)

#define RADIO_SHORTS_READY_START  (1UL << 0)
#define RADIO_INT_END             (1UL << 6)   /* (0x118 - 0x100) / 4 */
#define RADIO_IRQn                138U

/* Cortex-M33 system registers */
#define SCB_SCR               REG(0xE000ED10UL)
#define SCB_SCR_SEVONPEND     (1UL << 4)
#define NVIC_ICER(n)          REG(0xE000E180UL + 4U * (n))
#define NVIC_ICPR(n)          REG(0xE000E280UL + 4U * (n))

static inline void radio_irq_clear_pending(void)
{
    NVIC_ICPR(RADIO_IRQn / 32U) = 1UL << (RADIO_IRQn % 32U);
}

void radio_send(const uint8_t *packet)
{
    /* EasyDMA reads the buffer: packet must be in RAM and stay valid until END. */
    RADIO_PACKETPTR = (uint32_t)(uintptr_t)packet;

    RADIO_EVENTS_READY = 0;
    RADIO_EVENTS_END = 0;
    RADIO_EVENTS_DISABLED = 0;
    (void)RADIO_EVENTS_END;                      /* make sure the clears have landed */

    /* END wakes WFE through SEVONPEND: interrupt enabled in the peripheral,
     * kept disabled in the NVIC so no handler runs. */
    NVIC_ICER(RADIO_IRQn / 32U) = 1UL << (RADIO_IRQn % 32U);
    radio_irq_clear_pending();
    SCB_SCR |= SCB_SCR_SEVONPEND;
    RADIO_INTENSET00 = RADIO_INT_END;

    RADIO_SHORTS |= RADIO_SHORTS_READY_START;    /* ramp up, then start TX */
    __asm volatile ("dsb" ::: "memory");         /* buffer written before DMA starts */
    RADIO_TASKS_TXEN = 1;

    while (RADIO_EVENTS_END == 0U) {
        __asm volatile ("wfe" ::: "memory");
    }

    RADIO_INTENCLR00 = RADIO_INT_END;
    RADIO_EVENTS_END = 0;
    (void)RADIO_EVENTS_END;
    radio_irq_clear_pending();                   /* else the next WFE returns at once */

    RADIO_SHORTS &= ~RADIO_SHORTS_READY_START;
    RADIO_TASKS_DISABLE = 1;
    while (RADIO_EVENTS_DISABLED == 0U) {
        /* ramp-down takes a few microseconds */
    }
    RADIO_EVENTS_DISABLED = 0;
}
