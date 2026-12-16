/*
 * TM4C123GH6PM (silicon rev 7): Deep Sleep on LFIOSC, restore 80 MHz PLL on wake.
 * Assumes Run mode is 80 MHz from the PLL on the 16 MHz MOSC, configured through
 * RCC2 (USERCC2 = 1, DIV400 = 1, SYSDIV2 = 2, SYSDIV2LSB = 0), and that the wake
 * GPIO interrupt is already configured and enabled in the NVIC.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

#define SYSCTL_BASE         0x400FE000u
#define SYSCTL_RCC          REG32(SYSCTL_BASE + 0x060u)
#define SYSCTL_RCC2         REG32(SYSCTL_BASE + 0x070u)
#define SYSCTL_DSLPCLKCFG   REG32(SYSCTL_BASE + 0x144u)
#define SYSCTL_PLLSTAT      REG32(SYSCTL_BASE + 0x168u)

#define RCC_BYPASS          (1u << 11)
#define RCC_PWRDN           (1u << 13)
#define RCC2_BYPASS2        (1u << 11)
#define RCC2_PWRDN2         (1u << 13)
#define PLLSTAT_LOCK        (1u << 0)

#define DSLP_DSDIVORIDE_M   (0x3Fu << 23)
#define DSLP_DSOSCSRC_M     (0x7u << 4)
#define DSLP_DSOSCSRC_LFIOSC (0x3u << 4)

#define SCB_SCR             REG32(0xE000ED10u)
#define SCR_SLEEPDEEP       (1u << 2)

#define PLL_LOCK_TIMEOUT    100000u

void enter_deep_sleep(void)
{
    uint32_t primask;
    __asm volatile ("mrs %0, primask" : "=r" (primask));
    /* Mask interrupts so the wake ISR runs only after 80 MHz is restored;
       a pending interrupt still wakes the core from WFI. */
    __asm volatile ("cpsid i" ::: "memory");

    const uint32_t rcc  = SYSCTL_RCC;
    const uint32_t rcc2 = SYSCTL_RCC2;

    /* Deep Sleep clock: LFIOSC, divide by 1.
       Workaround for ti-tm4c123-clock-sysctl17 (SPMZ849 rev F, SYSCTL#17):
       never use DSDIVORIDE = 0x1; it is left at 0 (/1). */
    SYSCTL_DSLPCLKCFG = (SYSCTL_DSLPCLKCFG & ~(DSLP_DSDIVORIDE_M | DSLP_DSOSCSRC_M))
                        | DSLP_DSOSCSRC_LFIOSC;

    /* Workaround for ti-tm4c123-power-sysctl01 (SPMZ849 rev F, SYSCTL#01):
       with the PLL on MOSC as system clock and LFIOSC in Deep Sleep the device
       can fail to wake. Bypass the PLL (run from MOSC), then power it down. */
    SYSCTL_RCC2 = rcc2 | RCC2_BYPASS2;
    SYSCTL_RCC  = rcc  | RCC_BYPASS;
    SYSCTL_RCC2 = rcc2 | RCC2_BYPASS2 | RCC2_PWRDN2;
    SYSCTL_RCC  = rcc  | RCC_BYPASS | RCC_PWRDN;

    SCB_SCR |= SCR_SLEEPDEEP;
    /* WFI followed by a register write before continuing, per the pattern of
       ti-tm4c123-power-sysctl04 (SPMZ849 rev F, SYSCTL#04), so execution
       resumes only once the clocks are back. */
    __asm volatile ("dsb\n\twfi\n\tmov r0, #0\n\tisb" ::: "r0", "memory");
    SCB_SCR &= ~SCR_SLEEPDEEP;

    /* Power the PLL back up (still bypassed) and wait for lock. */
    SYSCTL_RCC  = rcc  | RCC_BYPASS;
    SYSCTL_RCC2 = rcc2 | RCC2_BYPASS2;

    uint32_t n = PLL_LOCK_TIMEOUT;
    while (((SYSCTL_PLLSTAT & PLLSTAT_LOCK) == 0u) && (--n != 0u)) {
    }

    if (n != 0u) {
        /* Locked: restore the original 80 MHz configuration. */
        SYSCTL_RCC  = rcc;
        SYSCTL_RCC2 = rcc2;
    }
    /* else: PLL did not lock; stay on MOSC (bypass) rather than clock from an
       unlocked PLL. */

    __asm volatile ("msr primask, %0" :: "r" (primask) : "memory");
}
