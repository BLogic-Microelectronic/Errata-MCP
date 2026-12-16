/* STM32H543RI rev A: LSE from an external 32.768 kHz square wave on OSC32_IN,
 * selected as RTC clock. Non-secure register aliases (RM0481). */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)        (*(volatile uint32_t *)(a))

#define PWR_BASE        0x44020800UL
#define PWR_DBPCR       REG32(PWR_BASE + 0x24U)
#define PWR_DBPCR_DBP   (1UL << 0)

#define RCC_BASE        0x44020C00UL
#define RCC_APB3ENR     REG32(RCC_BASE + 0xA8U)
#define RCC_APB3ENR_RTCAPBEN (1UL << 21)
#define RCC_BDCR        REG32(RCC_BASE + 0xF0U)
#define BDCR_LSEON      (1UL << 0)
#define BDCR_LSERDY     (1UL << 1)
#define BDCR_LSEBYP     (1UL << 2)
#define BDCR_LSEDRV_Msk (3UL << 3)
#define BDCR_LSEDRV_MH  (2UL << 3)
#define BDCR_LSEEXT     (1UL << 7)
#define BDCR_RTCSEL_Msk (3UL << 8)
#define BDCR_RTCSEL_LSE (1UL << 8)
#define BDCR_VSWRST     (1UL << 16)
#define BDCR_RTCEN      (1UL << 24)

#define LSE_TIMEOUT     2000000UL   /* loop iterations; generous at any SYSCLK */

static bool wait_bdcr(uint32_t mask, uint32_t val)
{
    for (uint32_t n = LSE_TIMEOUT; n != 0U; n--) {
        if ((RCC_BDCR & mask) == val) {
            return true;
        }
    }
    return false;
}

void lse_init(void)
{
    const uint32_t want = BDCR_LSEON | BDCR_LSEBYP | BDCR_LSEEXT;

    /* Backup domain write access. Left enabled on return: writing RTC_SCR /
     * TAMP_SCR with protection on hangs the system.
     * Workaround for st-stm32h5-543-rtc-tamp-write-protected-stuck (ES0683 rev 1, 2.10.3) */
    PWR_DBPCR |= PWR_DBPCR_DBP;
    while ((PWR_DBPCR & PWR_DBPCR_DBP) == 0U) { }

    /* Already configured (e.g. warm reset with backup domain kept)? */
    uint32_t bdcr = RCC_BDCR;
    if ((bdcr & (want | BDCR_LSERDY | BDCR_RTCSEL_Msk | BDCR_RTCEN)) ==
        (want | BDCR_LSERDY | BDCR_RTCSEL_LSE | BDCR_RTCEN)) {
        RCC_APB3ENR |= RCC_APB3ENR_RTCAPBEN;
        return;
    }

    /* RTCSEL is write-once: if another source is selected, reset the backup domain. */
    if ((bdcr & BDCR_RTCSEL_Msk) != 0U && (bdcr & BDCR_RTCSEL_Msk) != BDCR_RTCSEL_LSE) {
        RCC_BDCR |= BDCR_VSWRST;
        RCC_BDCR &= ~BDCR_VSWRST;
    }

    /* LSEBYP/LSEEXT/LSEDRV may only change while LSE is off. */
    RCC_BDCR &= ~BDCR_LSEON;
    if (!wait_bdcr(BDCR_LSERDY, 0U)) {
        return;
    }

    /* Digital bypass (LSEBYP = 1, LSEEXT = 1): analog bypass is unreliable.
     * Workaround for st-stm32h5-543-lse-analog-bypass-unreliable (ES0683 rev 1, 2.2.6)
     * LSEDRV = 00 is forbidden; keep a non-zero setting even though it is unused in bypass.
     * Workaround for st-stm32h5-543-lse-low-drive-not-functional (ES0683 rev 1, 2.2.9) */
    bdcr = RCC_BDCR & ~BDCR_LSEDRV_Msk;
    RCC_BDCR = bdcr | BDCR_LSEDRV_MH | BDCR_LSEBYP | BDCR_LSEEXT;
    RCC_BDCR |= BDCR_LSEON;
    if (!wait_bdcr(BDCR_LSERDY, BDCR_LSERDY)) {
        return;   /* No clock on OSC32_IN: leave the RTC unclocked. */
    }

    /* Select LSE as RTC kernel clock, enable it and the RTC APB clock. */
    RCC_BDCR = (RCC_BDCR & ~BDCR_RTCSEL_Msk) | BDCR_RTCSEL_LSE;
    RCC_BDCR |= BDCR_RTCEN;
    RCC_APB3ENR |= RCC_APB3ENR_RTCAPBEN;
    (void)RCC_APB3ENR;   /* read back so the clock is on before RTC access */
}
