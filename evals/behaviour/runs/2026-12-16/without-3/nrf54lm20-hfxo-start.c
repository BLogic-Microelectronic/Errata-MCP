/*
 * nRF54LM20A (rev 1) bare-metal HFXO start/stop.
 * CLOCK peripheral, secure mapping (bare metal runs in Secure state).
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)              (*(volatile uint32_t *)(addr))

/* CLOCK (shared with POWER), secure base. Peripheral ID 0x10E -> IRQ 270. */
#define CLOCK_BASE               0x5010E000UL
#define CLOCK_TASKS_XOSTART      REG32(CLOCK_BASE + 0x000UL)
#define CLOCK_TASKS_XOSTOP       REG32(CLOCK_BASE + 0x004UL)
#define CLOCK_EVENTS_XOSTARTED   REG32(CLOCK_BASE + 0x100UL)
#define CLOCK_INTENSET           REG32(CLOCK_BASE + 0x304UL)
#define CLOCK_INTENCLR           REG32(CLOCK_BASE + 0x308UL)

#define CLOCK_INT_XOSTARTED      (1UL << 0)

#define CLOCK_POWER_IRQn         270U

/* Cortex-M33 system registers */
#define SCB_SCR                  REG32(0xE000ED10UL)
#define SCB_SCR_SEVONPEND        (1UL << 4)
#define NVIC_ISER(n)             REG32(0xE000E100UL + 4UL * (n))
#define NVIC_ICPR(n)             REG32(0xE000E280UL + 4UL * (n))

#define IRQ_REG                  (CLOCK_POWER_IRQn / 32U)
#define IRQ_BIT                  (1UL << (CLOCK_POWER_IRQn % 32U))

static inline void dsb(void) { __asm volatile ("dsb 0xF" ::: "memory"); }
static inline void wfe(void) { __asm volatile ("wfe" ::: "memory"); }

void hfxo_start_and_wait(void)
{
    bool irq_enabled = (NVIC_ISER(IRQ_REG) & IRQ_BIT) != 0U;
    uint32_t scr = SCB_SCR;

    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;          /* make sure the clear has landed */

    /* Let the (NVIC-disabled) CLOCK IRQ wake WFE via SEVONPEND. */
    CLOCK_INTENSET = CLOCK_INT_XOSTARTED;
    NVIC_ICPR(IRQ_REG) = IRQ_BIT;
    SCB_SCR = scr | SCB_SCR_SEVONPEND;
    dsb();

    CLOCK_TASKS_XOSTART = 1;

    while (CLOCK_EVENTS_XOSTARTED == 0U) {
        wfe();
    }

    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;
    CLOCK_INTENCLR = CLOCK_INT_XOSTARTED;
    SCB_SCR = scr;
    if (!irq_enabled) {
        NVIC_ICPR(IRQ_REG) = IRQ_BIT;      /* drop the pend we caused */
    }
    dsb();
}

void hfxo_stop(void)
{
    CLOCK_EVENTS_XOSTARTED = 0;
    CLOCK_TASKS_XOSTOP = 1;
    dsb();
}
