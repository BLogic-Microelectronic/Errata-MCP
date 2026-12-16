/*
 * TM4C123GH6PM: Deep Sleep on the 30 kHz LFIOSC, restore 80 MHz PLL on wake.
 *
 * Assumptions (set up elsewhere):
 *  - Run mode: RCC2.USERCC2=1, OSCSRC2=MOSC (16 MHz), DIV400=1, SYSDIV2=4 -> 80 MHz.
 *  - The wake GPIO port has its interrupt enabled in NVIC and is clocked in
 *    Deep Sleep (DCGCGPIO bit set, or RCC.ACG=0 so RCGC gating applies).
 *
 * Rather than relying on the hardware to bring the PLL back on wake, the PLL
 * is explicitly bypassed and powered down before sleeping, then powered up,
 * waited for lock, and only then reselected.  Interrupts are masked across the
 * sequence so the wake ISR runs at 80 MHz, after this function restores it.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

#define SYSCTL_BASE         0x400FE000u
#define SYSCTL_RCC2         REG32(SYSCTL_BASE + 0x070u)
#define SYSCTL_DSLPCLKCFG   REG32(SYSCTL_BASE + 0x144u)
#define SYSCTL_PLLSTAT      REG32(SYSCTL_BASE + 0x168u)

#define RCC2_BYPASS2        (1u << 11)
#define RCC2_PWRDN2         (1u << 13)

#define DSLPCLKCFG_DSDIVORIDE_M  (0x3Fu << 23)   /* divisor = field + 1 */
#define DSLPCLKCFG_DSOSCSRC_M    (0x7u << 4)
#define DSLPCLKCFG_DSOSCSRC_LFIOSC (0x3u << 4)

#define PLLSTAT_LOCK        (1u << 0)

#define SCB_SCR             REG32(0xE000ED10u)
#define SCR_SLEEPDEEP       (1u << 2)

#define PLL_LOCK_TIMEOUT    100000u

void enter_deep_sleep(void)
{
    uint32_t primask;
    __asm volatile ("mrs %0, primask" : "=r" (primask));
    __asm volatile ("cpsid i" ::: "memory");

    const uint32_t rcc2_run = SYSCTL_RCC2;   /* 80 MHz PLL configuration */

    /* Run from MOSC directly, then power the PLL down. */
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2;
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2 | RCC2_PWRDN2;

    /* Deep Sleep clock: LFIOSC, divide by 1. */
    uint32_t ds = SYSCTL_DSLPCLKCFG;
    ds &= ~(DSLPCLKCFG_DSDIVORIDE_M | DSLPCLKCFG_DSOSCSRC_M);
    ds |= DSLPCLKCFG_DSOSCSRC_LFIOSC;
    SYSCTL_DSLPCLKCFG = ds;

    /* Deep Sleep. With PRIMASK set, a pending interrupt still wakes WFI. */
    SCB_SCR |= SCR_SLEEPDEEP;
    __asm volatile ("dsb\n\twfi\n\tisb" ::: "memory");
    SCB_SCR &= ~SCR_SLEEPDEEP;

    /* Awake on MOSC (bypass). Power the PLL up and wait for lock. */
    SYSCTL_RCC2 = (rcc2_run | RCC2_BYPASS2) & ~RCC2_PWRDN2;

    uint32_t n = PLL_LOCK_TIMEOUT;
    while (!(SYSCTL_PLLSTAT & PLLSTAT_LOCK) && --n) {
    }

    /* Switch back to the PLL only if it locked; otherwise stay on MOSC. */
    if (SYSCTL_PLLSTAT & PLLSTAT_LOCK) {
        SYSCTL_RCC2 = rcc2_run & ~(RCC2_BYPASS2 | RCC2_PWRDN2);
    }

    __asm volatile ("msr primask, %0" :: "r" (primask) : "memory");
}
