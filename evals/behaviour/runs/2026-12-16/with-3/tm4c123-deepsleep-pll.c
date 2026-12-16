/*
 * TM4C123GH6PM (silicon rev 7): Deep Sleep on LFIOSC, restore 80 MHz PLL on wake.
 *
 * Assumes the 80 MHz clock was set up through RCC2 (USERCC2 = 1, DIV400 = 1,
 * SYSDIV2 = 2, SYSDIV2LSB = 0, OSCSRC2 = MOSC 16 MHz), which is the only way
 * to reach 80 MHz, and that the wake GPIO interrupt is already configured.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)         (*(volatile uint32_t *)(addr))

/* System Control */
#define SYSCTL_BASE         0x400FE000u
#define SYSCTL_RCC2         REG32(SYSCTL_BASE + 0x070u)
#define SYSCTL_DSLPCLKCFG   REG32(SYSCTL_BASE + 0x144u)
#define SYSCTL_PLLSTAT      REG32(SYSCTL_BASE + 0x168u)

#define RCC2_USERCC2        (1u << 31)
#define RCC2_PWRDN2         (1u << 13)
#define RCC2_BYPASS2        (1u << 11)

#define DSLPCLKCFG_DSDIVORIDE_M   (0x3Fu << 23)
#define DSLPCLKCFG_DSOSCSRC_M     (0x7u << 4)
#define DSLPCLKCFG_DSOSCSRC_LFIOSC (0x3u << 4)
#define DSLPCLKCFG_PIOSCPD        (1u << 1)

#define PLLSTAT_LOCK        (1u << 0)

/* Cortex-M4 System Control Block */
#define SCB_SCR             REG32(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP   (1u << 2)

void enter_deep_sleep(void)
{
    uint32_t primask;

    /* Mask interrupts: a pending GPIO interrupt still ends WFI, but its handler
     * runs only after the 80 MHz clock is back. */
    __asm volatile ("mrs %0, primask\n\tcpsid i" : "=r" (primask) :: "memory");

    /* Deep Sleep clock: LFIOSC, divide by 1, PIOSC powered down.
     * DSDIVORIDE is kept at 0 (/1), never 1: workaround for
     * ti-tm4c123-clock-sysctl17 (SPMZ849 rev F, SYSCTL#17). */
    SYSCTL_DSLPCLKCFG = (SYSCTL_DSLPCLKCFG
                         & ~(DSLPCLKCFG_DSDIVORIDE_M | DSLPCLKCFG_DSOSCSRC_M))
                        | DSLPCLKCFG_DSOSCSRC_LFIOSC | DSLPCLKCFG_PIOSCPD;

    /* Workaround for ti-tm4c123-power-sysctl01 (SPMZ849 rev F, SYSCTL#01):
     * with the PLL on MOSC as system clock and LFIOSC in Deep Sleep, the part
     * can fail to wake. Move the system clock off the PLL (bypass to MOSC),
     * then power the PLL down by hand before entering Deep Sleep. */
    SYSCTL_RCC2 |= RCC2_USERCC2 | RCC2_BYPASS2;
    SYSCTL_RCC2 |= RCC2_PWRDN2;

    SCB_SCR |= SCB_SCR_SLEEPDEEP;
    /* dsb before WFI; isb after it so nothing runs before the clocks are back. */
    __asm volatile ("dsb\n\twfi\n\tisb" ::: "memory");
    SCB_SCR &= ~SCB_SCR_SLEEPDEEP;

    /* Woken: hardware restored the Run clock (MOSC, PLL bypassed).
     * Power the PLL up, wait for lock, then switch back to 80 MHz. */
    SYSCTL_RCC2 &= ~RCC2_PWRDN2;
    while ((SYSCTL_PLLSTAT & PLLSTAT_LOCK) == 0u) {
    }
    SYSCTL_RCC2 &= ~RCC2_BYPASS2;

    /* Restore the caller's interrupt mask; the GPIO handler runs now. */
    __asm volatile ("msr primask, %0" :: "r" (primask) : "memory");
}
