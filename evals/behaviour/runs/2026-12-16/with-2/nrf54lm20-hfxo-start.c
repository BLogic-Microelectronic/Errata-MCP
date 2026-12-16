/*
 * nRF54LM20A rev 1, bare metal: start/stop the HFXO (CLOCK.XO).
 * Assumes the CPU runs in Secure state (CLOCK at its secure address) and
 * that the CLOCK_POWER IRQ is not enabled in the NVIC by the application.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr) (*(volatile uint32_t *)(addr))

/* CLOCK peripheral (secure mapping) */
#define CLOCK_BASE              0x5010E000UL
#define CLOCK_TASKS_XOSTART     REG32(CLOCK_BASE + 0x000UL)
#define CLOCK_TASKS_XOSTOP      REG32(CLOCK_BASE + 0x004UL)
#define CLOCK_TASKS_PLLSTART    REG32(CLOCK_BASE + 0x008UL)
#define CLOCK_TASKS_PLLSTOP     REG32(CLOCK_BASE + 0x00CUL)
#define CLOCK_EVENTS_XOSTARTED  REG32(CLOCK_BASE + 0x100UL)
#define CLOCK_INTENSET          REG32(CLOCK_BASE + 0x304UL)
#define CLOCK_INTENCLR          REG32(CLOCK_BASE + 0x308UL)
#define CLOCK_INT_XOSTARTED     (1UL << 0)

/* CLOCK_POWER interrupt number = peripheral ID (0x10E) */
#define CLOCK_IRQN              270U
#define NVIC_ICPR(n)            REG32(0xE000E280UL + 4UL * ((n) >> 5))
#define NVIC_BIT(n)             (1UL << ((n) & 31U))

/* System Control Block */
#define SCB_SCR                 REG32(0xE000ED10UL)
#define SCB_SCR_SEVONPEND       (1UL << 4)

static inline void dsb(void) { __asm volatile ("dsb 0xF" ::: "memory"); }

void hfxo_start_and_wait(void)
{
    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;           /* make sure the clear has landed */
    NVIC_ICPR(CLOCK_IRQN) = NVIC_BIT(CLOCK_IRQN);

    /* Let the (NVIC-disabled) CLOCK interrupt wake WFE via SEVONPEND. */
    CLOCK_INTENSET = CLOCK_INT_XOSTARTED;
    SCB_SCR |= SCB_SCR_SEVONPEND;

    /* Workaround for nordic-nrf54l-lm20a-clock-xostart-without-pll
     * (nRF54LM20A-Rev1-Errata v1.0, Anomaly 39): trigger PLLSTART before
     * XOSTART, since the CPU sleeps while the XO starts. */
    CLOCK_TASKS_PLLSTART = 1;
    CLOCK_TASKS_XOSTART = 1;
    dsb();

    while (CLOCK_EVENTS_XOSTARTED == 0) {
        __asm volatile ("wfe" ::: "memory");
    }

    CLOCK_INTENCLR = CLOCK_INT_XOSTARTED;
    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;
    NVIC_ICPR(CLOCK_IRQN) = NVIC_BIT(CLOCK_IRQN);
    dsb();
}

void hfxo_stop(void)
{
    CLOCK_TASKS_XOSTOP = 1;
    /* Workaround for nordic-nrf54l-lm20a-clock-xostart-without-pll
     * (nRF54LM20A-Rev1-Errata v1.0, Anomaly 39): trigger PLLSTOP after
     * XOSTOP. */
    CLOCK_TASKS_PLLSTOP = 1;
    dsb();
}
