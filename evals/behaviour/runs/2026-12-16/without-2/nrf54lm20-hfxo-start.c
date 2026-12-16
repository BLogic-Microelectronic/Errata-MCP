/*
 * nRF54LM20A HFXO start/stop, bare metal.
 *
 * Assumes secure-mode execution (CLOCK at its secure alias) and that the
 * CLOCK_POWER interrupt is not serviced by an ISR that clears XOSTARTED.
 * The interrupt is enabled in the peripheral only, so with SCR.SEVONPEND
 * the pending NVIC line generates the event that wakes WFE.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)                (*(volatile uint32_t *)(a))

/* CLOCK peripheral (secure alias) */
#define CLOCK_BASE              0x5010E000UL
#define CLOCK_TASKS_XOSTART     REG32(CLOCK_BASE + 0x000UL)
#define CLOCK_TASKS_XOSTOP      REG32(CLOCK_BASE + 0x004UL)
#define CLOCK_EVENTS_XOSTARTED  REG32(CLOCK_BASE + 0x100UL)
#define CLOCK_INTENSET          REG32(CLOCK_BASE + 0x304UL)
#define CLOCK_INTENCLR          REG32(CLOCK_BASE + 0x308UL)
#define CLOCK_INT_XOSTARTED     (1UL << 0)

/* CLOCK_POWER IRQ number = peripheral ID = (base >> 12) & 0x1FF */
#define CLOCK_POWER_IRQn        ((CLOCK_BASE >> 12) & 0x1FFUL)

/* Cortex-M33 system registers */
#define SCB_SCR                 REG32(0xE000ED10UL)
#define SCB_SCR_SEVONPEND       (1UL << 4)
#define NVIC_ICPR(n)            REG32(0xE000E280UL + 4UL * ((n) >> 5))

void hfxo_start_and_wait(void)
{
    const uint32_t scr = SCB_SCR;

    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;               /* flush write */
    NVIC_ICPR(CLOCK_POWER_IRQn) = 1UL << (CLOCK_POWER_IRQn & 31U);

    SCB_SCR = scr | SCB_SCR_SEVONPEND;
    CLOCK_INTENSET = CLOCK_INT_XOSTARTED;

    CLOCK_TASKS_XOSTART = 1;

    while (CLOCK_EVENTS_XOSTARTED == 0U) {
        __asm volatile ("wfe" ::: "memory");
    }

    CLOCK_INTENCLR = CLOCK_INT_XOSTARTED;
    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;
    NVIC_ICPR(CLOCK_POWER_IRQn) = 1UL << (CLOCK_POWER_IRQn & 31U);

    SCB_SCR = scr;
    __asm volatile ("dsb\n\tisb" ::: "memory");
}

void hfxo_stop(void)
{
    CLOCK_TASKS_XOSTOP = 1;
}
