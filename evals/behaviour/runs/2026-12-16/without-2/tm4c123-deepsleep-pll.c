/*
 * TM4C123GH6PM (rev 7): enter Deep Sleep clocked from the 30 kHz LFIOSC,
 * wake on a GPIO interrupt, and restore 80 MHz (16 MHz MOSC -> PLL, /5 of 400 MHz).
 *
 * Rather than relying on the hardware's automatic restore of the PLL-based
 * Run-mode clock on wake, the Run-mode clock is parked on the PIOSC (PLL
 * bypassed and powered down) before sleeping. On wake the core runs from the
 * PIOSC, then the MOSC and PLL are brought back explicitly and the PLL is
 * only selected after it reports lock.
 *
 * Preconditions (caller): RCC2 is in use (USERCC2 = 1, DIV400 = 1) for 80 MHz;
 * the wake GPIO port is enabled in DCGCGPIO and its interrupt is enabled in
 * the NVIC.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

/* System Control */
#define SYSCTL_RIS          REG32(0x400FE050u)
#define SYSCTL_MISC         REG32(0x400FE058u)
#define SYSCTL_RCC          REG32(0x400FE060u)
#define SYSCTL_RCC2         REG32(0x400FE070u)
#define SYSCTL_DSLPCLKCFG   REG32(0x400FE144u)

#define RIS_PLLLRIS         (1u << 6)
#define RIS_MOSCPUPRIS      (1u << 8)
#define MISC_PLLLMIS        (1u << 6)
#define MISC_MOSCPUPMIS     (1u << 8)

#define RCC_MOSCDIS         (1u << 0)

#define RCC2_BYPASS2        (1u << 11)
#define RCC2_PWRDN2         (1u << 13)
#define RCC2_OSCSRC2_M      (7u << 4)
#define RCC2_OSCSRC2_MOSC   (0u << 4)
#define RCC2_OSCSRC2_PIOSC  (1u << 4)

#define DSLP_DSDIVORIDE_M   (0x3Fu << 23)   /* divide by (n + 1) */
#define DSLP_DSOSCSRC_M     (7u << 4)
#define DSLP_DSOSCSRC_LFIOSC (3u << 4)

/* Cortex-M4 System Control Block */
#define SCB_SCR             REG32(0xE000ED10u)
#define SCR_SLEEPDEEP       (1u << 2)

#define OSC_TIMEOUT         200000u          /* ~12 ms at 16 MHz, bounded waits */

static inline bool wait_ris(uint32_t mask)
{
    for (uint32_t n = 0; n < OSC_TIMEOUT; n++) {
        if (SYSCTL_RIS & mask)
            return true;
    }
    return false;
}

void enter_deep_sleep(void)
{
    uint32_t primask;
    __asm volatile ("mrs %0, primask" : "=r" (primask));
    __asm volatile ("cpsid i" ::: "memory");     /* WFI still wakes on pending IRQ */

    /* Run-mode 80 MHz configuration to restore later. */
    const uint32_t rcc2_run = SYSCTL_RCC2 & ~(RCC2_BYPASS2 | RCC2_PWRDN2);

    /* Park Run-mode clock: bypass PLL, switch to PIOSC, power down PLL. */
    SYSCTL_RCC2 = rcc2_run | RCC2_BYPASS2;
    SYSCTL_RCC2 = (rcc2_run & ~RCC2_OSCSRC2_M) | RCC2_BYPASS2 |
                  RCC2_OSCSRC2_PIOSC | RCC2_PWRDN2;

    /* Deep-Sleep clock: LFIOSC, no divider. */
    SYSCTL_DSLPCLKCFG = (SYSCTL_DSLPCLKCFG & ~(DSLP_DSDIVORIDE_M | DSLP_DSOSCSRC_M)) |
                        DSLP_DSOSCSRC_LFIOSC;

    SYSCTL_MISC = MISC_PLLLMIS | MISC_MOSCPUPMIS;   /* clear stale status */

    SCB_SCR |= SCR_SLEEPDEEP;
    __asm volatile ("dsb\n\twfi\n\tisb" ::: "memory");
    SCB_SCR &= ~SCR_SLEEPDEEP;

    /* Awake, running from PIOSC (16 MHz). Make sure the MOSC is up. */
    SYSCTL_RCC &= ~RCC_MOSCDIS;
    (void)wait_ris(RIS_MOSCPUPRIS);                 /* bounded settle time */

    /* MOSC as source, PLL powered, still bypassed until lock. */
    SYSCTL_MISC = MISC_PLLLMIS;
    SYSCTL_RCC2 = (rcc2_run & ~RCC2_OSCSRC2_M) | RCC2_OSCSRC2_MOSC | RCC2_BYPASS2;

    if (wait_ris(RIS_PLLLRIS))
        SYSCTL_RCC2 = rcc2_run;                     /* back to 80 MHz from PLL */
    /* else: stay on 16 MHz MOSC bypass rather than run from an unlocked PLL */

    if (!(primask & 1u))
        __asm volatile ("cpsie i" ::: "memory");    /* wake ISR runs at 80 MHz */
}
