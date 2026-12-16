/*
 * STM32H543RI (rev A): LSE from an external 32.768 kHz square wave on
 * OSC32_IN (no crystal), selected as the RTC clock.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)        (*(volatile uint32_t *)(addr))

/* Non-secure aliases (RM0481) */
#define PWR_BASE           0x44020800UL
#define RCC_BASE           0x44020C00UL

#define PWR_DBPCR          REG32(PWR_BASE + 0x28UL)
#define PWR_DBPCR_DBP      (1UL << 0)

#define RCC_BDCR           REG32(RCC_BASE + 0xF0UL)
#define RCC_BDCR_LSEON     (1UL << 0)
#define RCC_BDCR_LSERDY    (1UL << 1)
#define RCC_BDCR_LSEBYP    (1UL << 2)
#define RCC_BDCR_LSEDRV_Pos 3U
#define RCC_BDCR_LSEDRV    (3UL << RCC_BDCR_LSEDRV_Pos)
#define RCC_BDCR_LSEEXT    (1UL << 7)
#define RCC_BDCR_RTCSEL_Pos 8U
#define RCC_BDCR_RTCSEL    (3UL << RCC_BDCR_RTCSEL_Pos)
#define RCC_BDCR_RTCSEL_LSE (1UL << RCC_BDCR_RTCSEL_Pos)
#define RCC_BDCR_RTCEN     (1UL << 15)
#define RCC_BDCR_VSWRST    (1UL << 16)

#define LSE_READY_TIMEOUT  2000000UL   /* polling iterations */

static bool wait_set(volatile uint32_t *reg, uint32_t mask)
{
    for (uint32_t n = LSE_READY_TIMEOUT; n != 0U; n--) {
        if ((*reg & mask) == mask) {
            return true;
        }
    }
    return false;
}

void lse_init(void)
{
    /* Unlock the backup domain (RCC_BDCR is write-protected). */
    PWR_DBPCR |= PWR_DBPCR_DBP;
    (void)wait_set(&PWR_DBPCR, PWR_DBPCR_DBP);

    uint32_t bdcr = RCC_BDCR;

    /* Already configured (e.g. after a warm reset): keep RTC running. */
    if (((bdcr & RCC_BDCR_RTCSEL) == RCC_BDCR_RTCSEL_LSE) &&
        ((bdcr & (RCC_BDCR_LSEON | RCC_BDCR_LSERDY | RCC_BDCR_LSEBYP |
                  RCC_BDCR_LSEEXT | RCC_BDCR_RTCEN)) ==
         (RCC_BDCR_LSEON | RCC_BDCR_LSERDY | RCC_BDCR_LSEBYP |
          RCC_BDCR_LSEEXT | RCC_BDCR_RTCEN))) {
        return;
    }

    /*
     * RTCSEL can only be written once after a backup domain reset, and
     * LSEBYP/LSEEXT only while LSE is off: reset the backup domain if it
     * holds another configuration. This clears RTC and backup registers.
     */
    if ((bdcr & (RCC_BDCR_RTCSEL | RCC_BDCR_LSEON)) != 0U) {
        RCC_BDCR |= RCC_BDCR_VSWRST;
        RCC_BDCR &= ~RCC_BDCR_VSWRST;
    }

    /*
     * Workaround for st-stm32h5-543-lse-analog-bypass-unreliable
     * (ES0683 rev 1, section 2.2.6): analog bypass (LSEBYP=1, LSEEXT=0)
     * may misbehave; use digital bypass (LSEBYP=1, LSEEXT=1), which also
     * suits a full-swing square-wave source.
     *
     * Workaround for st-stm32h5-543-lse-low-drive-not-functional
     * (ES0683 rev 1, section 2.2.9): never leave LSEDRV = 00. Drive is
     * unused in bypass, but keep it at medium-high to stay compliant.
     */
    bdcr = RCC_BDCR;
    bdcr &= ~RCC_BDCR_LSEDRV;
    bdcr |= (2UL << RCC_BDCR_LSEDRV_Pos) | RCC_BDCR_LSEBYP | RCC_BDCR_LSEEXT;
    RCC_BDCR = bdcr;

    RCC_BDCR |= RCC_BDCR_LSEON;
    if (!wait_set(&RCC_BDCR, RCC_BDCR_LSERDY)) {
        /* No clock on OSC32_IN: leave RTC unclocked rather than hang. */
        return;
    }

    /* Select LSE as RTC clock and enable the RTC kernel clock. */
    bdcr = RCC_BDCR & ~RCC_BDCR_RTCSEL;
    RCC_BDCR = bdcr | RCC_BDCR_RTCSEL_LSE;
    RCC_BDCR |= RCC_BDCR_RTCEN;
}
