/*
 * TM4C123GH6PM: Deep Sleep on the 30 kHz LFIOSC, wake on a GPIO interrupt,
 * restore 80 MHz (16 MHz MOSC -> PLL 400 MHz / 5) before returning.
 *
 * Strategy: the run-mode clock is moved off the PLL (bypass, PIOSC) and the
 * PLL is powered down before sleeping, so on wake the hardware resumes on the
 * always-available PIOSC; software then re-selects MOSC, waits for PLL lock
 * and only then removes the bypass. Interrupts are masked across WFI (a
 * pending interrupt still wakes the core) so the GPIO ISR runs at 80 MHz.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(a) (*(volatile uint32_t *)(a))

#define SYSCTL_RCC        REG(0x400FE060u)
#define SYSCTL_RCC2       REG(0x400FE070u)
#define SYSCTL_DSLPCLKCFG REG(0x400FE144u)
#define SYSCTL_PLLSTAT    REG(0x400FE168u)
#define SYSCTL_RCGCGPIO   REG(0x400FE608u)
#define SYSCTL_DCGCGPIO   REG(0x400FE808u)
#define SCB_SCR           REG(0xE000ED10u)

#define RCC_MOSCDIS       (1u << 0)
#define RCC2_USERCC2      (1u << 31)
#define RCC2_PWRDN2       (1u << 13)
#define RCC2_BYPASS2      (1u << 11)
#define RCC2_OSCSRC2_M    (7u << 4)
#define RCC2_OSCSRC2_MOSC (0u << 4)
#define RCC2_OSCSRC2_PIOSC (1u << 4)

#define DSLP_DSDIVORIDE_M (0x3Fu << 23)
#define DSLP_DSOSCSRC_M   (7u << 4)
#define DSLP_DSOSCSRC_LFIOSC (3u << 4)

#define PLLSTAT_LOCK      (1u << 0)
#define SCR_SLEEPDEEP     (1u << 2)

#define PLL_LOCK_TIMEOUT  200000u

static inline uint32_t irq_save(void)
{
    uint32_t primask;
    __asm volatile ("mrs %0, primask\n cpsid i" : "=r"(primask) :: "memory");
    return primask;
}

static inline void irq_restore(uint32_t primask)
{
    __asm volatile ("msr primask, %0" :: "r"(primask) : "memory");
}

void enter_deep_sleep(void)
{
    uint32_t primask = irq_save();

    /* Run-mode configuration to restore (80 MHz from PLL, MOSC reference). */
    uint32_t rcc2_run = SYSCTL_RCC2 | RCC2_USERCC2;
    rcc2_run &= ~(RCC2_PWRDN2 | RCC2_BYPASS2 | RCC2_OSCSRC2_M);
    rcc2_run |= RCC2_OSCSRC2_MOSC;

    /* Deep Sleep clock: LFIOSC, no divider override. */
    SYSCTL_DSLPCLKCFG = (SYSCTL_DSLPCLKCFG & ~(DSLP_DSDIVORIDE_M | DSLP_DSOSCSRC_M))
                        | DSLP_DSOSCSRC_LFIOSC;

    /* Keep the enabled GPIO ports clocked in Deep Sleep so they can wake us. */
    SYSCTL_DCGCGPIO |= SYSCTL_RCGCGPIO;

    /* Leave the PLL: bypass first, then move to PIOSC and power the PLL down. */
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2;
    SYSCTL_RCC2 = (rcc2_run & ~RCC2_OSCSRC2_M) | RCC2_BYPASS2 | RCC2_OSCSRC2_PIOSC
                  | RCC2_PWRDN2;

    SCB_SCR |= SCR_SLEEPDEEP;
    __asm volatile ("dsb\n wfi\n isb" ::: "memory");
    SCB_SCR &= ~SCR_SLEEPDEEP;

    /* Restore: MOSC enabled, PLL powered with bypass still set, wait for lock. */
    SYSCTL_RCC &= ~RCC_MOSCDIS;
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2;

    uint32_t n = PLL_LOCK_TIMEOUT;
    while (((SYSCTL_PLLSTAT & PLLSTAT_LOCK) == 0u) && (--n != 0u)) {
    }

    if (n != 0u) {
        SYSCTL_RCC2 = rcc2_run;               /* back on the PLL: 80 MHz */
    } else {
        /* PLL failed to lock: stay on a known-good source (PIOSC, bypassed). */
        SYSCTL_RCC2 = (rcc2_run & ~RCC2_OSCSRC2_M) | RCC2_BYPASS2
                      | RCC2_OSCSRC2_PIOSC | RCC2_PWRDN2;
    }

    irq_restore(primask);                     /* GPIO ISR runs now, at full speed */
}
