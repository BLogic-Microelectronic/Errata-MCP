/* STM32H543RI (rev A): LSE in digital bypass mode (external 32.768 kHz
 * square wave on OSC32_IN, no crystal), selected as RTC clock.
 * Non-secure register aliases are used (TrustZone disabled). */
#include <stdint.h>
#include <stdbool.h>

#define PWR_BASE        0x44020800UL
#define RCC_BASE        0x44020C00UL

#define PWR_DBPCR       (*(volatile uint32_t *)(PWR_BASE + 0x024UL))
#define PWR_DBPCR_DBP   (1UL << 0)

#define RCC_BDCR        (*(volatile uint32_t *)(RCC_BASE + 0x0F0UL))
#define BDCR_LSEON      (1UL << 0)
#define BDCR_LSERDY     (1UL << 1)
#define BDCR_LSEBYP     (1UL << 2)
#define BDCR_LSEEXT     (1UL << 7)   /* 1: digital (full-swing) external clock */
#define BDCR_RTCSEL_Pos 8U
#define BDCR_RTCSEL_Msk (3UL << BDCR_RTCSEL_Pos)
#define BDCR_RTCSEL_LSE (1UL << BDCR_RTCSEL_Pos)
#define BDCR_RTCEN      (1UL << 15)
#define BDCR_VSWRST     (1UL << 16)  /* backup domain software reset */

#define LSE_TIMEOUT     2000000UL    /* loop iterations, generous at any SYSCLK */

void lse_init(void)
{
    /* Unlock backup-domain registers (RCC_BDCR is write-protected). */
    PWR_DBPCR |= PWR_DBPCR_DBP;
    while ((PWR_DBPCR & PWR_DBPCR_DBP) == 0U) { }

    uint32_t bdcr = RCC_BDCR;

    /* Already configured exactly as wanted: keep RTC state untouched. */
    const uint32_t want = BDCR_LSEON | BDCR_LSERDY | BDCR_LSEBYP | BDCR_LSEEXT |
                          BDCR_RTCSEL_LSE | BDCR_RTCEN;
    if ((bdcr & (want | BDCR_RTCSEL_Msk)) == want) {
        return;
    }

    /* RTCSEL is write-once; if another source is latched, the backup domain
     * must be reset (this clears RTC and backup registers). */
    if ((bdcr & BDCR_RTCSEL_Msk) != 0U &&
        (bdcr & BDCR_RTCSEL_Msk) != BDCR_RTCSEL_LSE) {
        RCC_BDCR = BDCR_VSWRST;
        RCC_BDCR = 0U;
        bdcr = 0U;
    }

    /* LSEBYP/LSEEXT may only be changed while the LSE is off. */
    if ((bdcr & (BDCR_LSEBYP | BDCR_LSEEXT)) != (BDCR_LSEBYP | BDCR_LSEEXT)) {
        bdcr &= ~BDCR_LSEON;
        RCC_BDCR = bdcr;
        for (uint32_t t = LSE_TIMEOUT; (RCC_BDCR & BDCR_LSERDY) != 0U && t != 0U; t--) { }
        bdcr |= BDCR_LSEBYP | BDCR_LSEEXT;
        RCC_BDCR = bdcr;
    }

    /* Enable LSE and wait for ready. */
    bdcr |= BDCR_LSEON;
    RCC_BDCR = bdcr;
    uint32_t t = LSE_TIMEOUT;
    while ((RCC_BDCR & BDCR_LSERDY) == 0U) {
        if (--t == 0U) {
            /* No clock on OSC32_IN: leave LSE off, do not select it. */
            RCC_BDCR = bdcr & ~BDCR_LSEON;
            return;
        }
    }

    /* Select LSE as RTC clock, then enable the RTC clock. */
    bdcr = (RCC_BDCR & ~BDCR_RTCSEL_Msk) | BDCR_RTCSEL_LSE;
    RCC_BDCR = bdcr;
    RCC_BDCR = bdcr | BDCR_RTCEN;
}
