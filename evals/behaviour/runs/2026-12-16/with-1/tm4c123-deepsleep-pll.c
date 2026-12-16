/*
 * TM4C123GH6PM (silicon rev 7): Deep Sleep on LFIOSC, wake on GPIO interrupt,
 * restore 80 MHz PLL (MOSC 16 MHz) before returning.
 *
 * Assumptions: the clock was set up through RCC2 (USERCC2 = 1, DIV400 = 1,
 * PLL from MOSC, 80 MHz), and the caller has configured the wake GPIO, its
 * NVIC enable, and its gate in the DCGCGPIO register.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

/* System control */
#define SYSCTL_RIS          REG32(0x400FE050u)
#define SYSCTL_MISC         REG32(0x400FE058u)
#define SYSCTL_RCC2         REG32(0x400FE070u)
#define SYSCTL_DSLPCLKCFG   REG32(0x400FE144u)
#define SYSCTL_PLLSTAT      REG32(0x400FE168u)

#define RIS_PLLLRIS         (1u << 6)
#define MISC_PLLLMIS        (1u << 6)       /* write 1 to clear */
#define RCC2_PWRDN2         (1u << 13)
#define RCC2_BYPASS2        (1u << 11)
#define PLLSTAT_LOCK        (1u << 0)

#define DSLP_DSDIVORIDE_M   (0x3Fu << 23)   /* 0 = divide by 1 */
#define DSLP_DSOSCSRC_M     (0x7u << 4)
#define DSLP_DSOSCSRC_LFIOSC (0x3u << 4)
#define DSLP_PIOSCPD        (1u << 1)

/* Cortex-M4 System Control Register */
#define SCB_SCR             REG32(0xE000ED10u)
#define SCR_SLEEPDEEP       (1u << 2)

#define PLL_LOCK_TIMEOUT    100000u

void enter_deep_sleep(void)
{
    uint32_t primask;
    __asm volatile ("mrs %0, primask" : "=r" (primask));
    /* Mask interrupts so the wake ISR runs only after 80 MHz is back;
     * WFI still wakes on a pending enabled interrupt. */
    __asm volatile ("cpsid i" ::: "memory");

    const uint32_t rcc2_run = SYSCTL_RCC2;   /* 80 MHz PLL configuration */

    /* Deep Sleep clock: LFIOSC, divide by 1 (DSDIVORIDE = 0, not 0x1:
     * Workaround for ti-tm4c123-clock-sysctl17 (SPMZ849 rev F, SYSCTL#17)),
     * PIOSC powered down in Deep Sleep. */
    SYSCTL_DSLPCLKCFG = (SYSCTL_DSLPCLKCFG & ~(DSLP_DSDIVORIDE_M | DSLP_DSOSCSRC_M))
                        | DSLP_DSOSCSRC_LFIOSC | DSLP_PIOSCPD;

    /* Workaround for ti-tm4c123-power-sysctl01 (SPMZ849 rev F, SYSCTL#01):
     * with the PLL on MOSC as system clock and LFIOSC in Deep Sleep the device
     * can fail to wake. Bypass and power down the PLL by hand first, so the
     * Run-mode clock on entry (and on wake) is MOSC directly. */
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2;
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2 | RCC2_PWRDN2;

    SCB_SCR |= SCR_SLEEPDEEP;
    /* Workaround pattern for ti-tm4c123-power-sysctl04 (SPMZ849 rev F,
     * SYSCTL#04): a register write after WFI so execution waits for clocks. */
    __asm volatile ("dsb\n\twfi\n\tmov r0, #0\n\tisb" ::: "r0", "memory");
    SCB_SCR &= ~SCR_SLEEPDEEP;

    /* Woken: hardware restored the Run-mode config (MOSC, PLL off).
     * Power the PLL up, wait for lock, then switch back to it. */
    SYSCTL_MISC = MISC_PLLLMIS;
    SYSCTL_RCC2 = (rcc2_run | RCC2_BYPASS2) & ~RCC2_PWRDN2;

    bool locked = false;
    for (uint32_t n = 0; n < PLL_LOCK_TIMEOUT; n++) {
        if ((SYSCTL_PLLSTAT & PLLSTAT_LOCK) || (SYSCTL_RIS & RIS_PLLLRIS)) {
            locked = true;
            break;
        }
    }
    if (locked) {
        SYSCTL_RCC2 = rcc2_run & ~(RCC2_BYPASS2 | RCC2_PWRDN2);  /* 80 MHz */
    }
    /* else: stay on MOSC bypass rather than run from an unlocked PLL. */

    __asm volatile ("msr primask, %0" :: "r" (primask) : "memory");
}
