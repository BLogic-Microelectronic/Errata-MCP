/* nRF54LM20A rev 1, bare metal: HFXO start/stop with WFE sleep. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a) (*(volatile uint32_t *)(a))

/* CLOCK (secure alias). Peripheral ID 0x10E -> shared CLOCK/POWER IRQ 270. */
#define CLOCK_BASE              0x5010E000UL
#define CLOCK_TASKS_XOSTART     REG32(CLOCK_BASE + 0x000)
#define CLOCK_TASKS_XOSTOP      REG32(CLOCK_BASE + 0x004)
#define CLOCK_TASKS_PLLSTART    REG32(CLOCK_BASE + 0x008)
#define CLOCK_TASKS_PLLSTOP     REG32(CLOCK_BASE + 0x00C)
#define CLOCK_EVENTS_XOSTARTED  REG32(CLOCK_BASE + 0x100)
#define CLOCK_INTENSET          REG32(CLOCK_BASE + 0x304)
#define CLOCK_INTENCLR          REG32(CLOCK_BASE + 0x308)
#define CLOCK_INT_XOSTARTED     (1UL << 0)
#define CLOCK_IRQN              270U

/* Cortex-M33 system registers */
#define SCB_SCR                 REG32(0xE000ED10UL)
#define SCB_SCR_SEVONPEND       (1UL << 4)
#define NVIC_ICPR(n)            REG32(0xE000E280UL + 4UL * (n))

static inline void clock_irq_clear_pending(void)
{
    NVIC_ICPR(CLOCK_IRQN / 32U) = 1UL << (CLOCK_IRQN % 32U);
}

void hfxo_start_and_wait(void)
{
    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;              /* flush write before sleeping */

    /* Let the XOSTARTED event set the IRQ pending bit (IRQ stays disabled in
     * the NVIC); with SEVONPEND the pending transition wakes WFE. */
    clock_irq_clear_pending();
    CLOCK_INTENSET = CLOCK_INT_XOSTARTED;
    SCB_SCR |= SCB_SCR_SEVONPEND;

    /* Workaround for nordic-nrf54l-lm20a-clock-xostart-without-pll
     * (nRF54LM20A-Rev1-Errata v1.0, Anomaly 39): trigger PLLSTART before
     * XOSTART, since the CPU sleeps while the XO starts. */
    CLOCK_TASKS_PLLSTART = 1;
    CLOCK_TASKS_XOSTART = 1;

    while (CLOCK_EVENTS_XOSTARTED == 0U) {
        __asm volatile ("wfe" ::: "memory");
    }

    CLOCK_EVENTS_XOSTARTED = 0;
    CLOCK_INTENCLR = CLOCK_INT_XOSTARTED;
    (void)CLOCK_INTENCLR;
    clock_irq_clear_pending();
}

void hfxo_stop(void)
{
    CLOCK_TASKS_XOSTOP = 1;
    /* Workaround for nordic-nrf54l-lm20a-clock-xostart-without-pll
     * (nRF54LM20A-Rev1-Errata v1.0, Anomaly 39): trigger PLLSTOP after
     * XOSTOP. */
    CLOCK_TASKS_PLLSTOP = 1;
}
