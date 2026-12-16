/* STM32H543RI: LSE in bypass mode (external 32.768 kHz square wave on OSC32_IN)
 * selected as RTC clock. Non-secure register aliases (RM0481). */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)        (*(volatile uint32_t *)(a))

#define PWR_BASE        0x44020800u
#define PWR_DBPCR       REG32(PWR_BASE + 0x24u)
#define PWR_DBPCR_DBP   (1u << 0)

#define RCC_BASE        0x44020C00u
#define RCC_BDCR        REG32(RCC_BASE + 0xF0u)
#define RCC_APB3ENR     REG32(RCC_BASE + 0xA8u)
#define RCC_APB3ENR_RTCAPBEN (1u << 21)

#define BDCR_LSEON      (1u << 0)
#define BDCR_LSERDY     (1u << 1)
#define BDCR_LSEBYP     (1u << 2)
#define BDCR_LSEEXT     (1u << 7)   /* 1 = digital mode: must stay 0 when RTC uses LSE */
#define BDCR_RTCSEL_Pos 8u
#define BDCR_RTCSEL_Msk (3u << BDCR_RTCSEL_Pos)
#define BDCR_RTCSEL_LSE (1u << BDCR_RTCSEL_Pos)
#define BDCR_RTCEN      (1u << 15)
#define BDCR_VSWRST     (1u << 16)

#define LSE_TIMEOUT     2000000u

static bool wait_bdcr(uint32_t mask, uint32_t val)
{
    for (uint32_t n = LSE_TIMEOUT; n != 0u; n--) {
        if ((RCC_BDCR & mask) == val) {
            return true;
        }
    }
    return false;
}

void lse_init(void)
{
    const uint32_t want = BDCR_LSEON | BDCR_LSEBYP | BDCR_LSERDY | BDCR_RTCSEL_LSE | BDCR_RTCEN;
    const uint32_t chk  = want | BDCR_LSEEXT | BDCR_RTCSEL_Msk;

    RCC_APB3ENR |= RCC_APB3ENR_RTCAPBEN;
    (void)RCC_APB3ENR;

    /* Unlock the backup domain. */
    PWR_DBPCR |= PWR_DBPCR_DBP;
    while ((PWR_DBPCR & PWR_DBPCR_DBP) == 0u) { }

    /* Already running from bypassed LSE (e.g. warm reset): keep the RTC untouched. */
    if ((RCC_BDCR & chk) == want) {
        return;
    }

    /* RTCSEL can only be changed after a backup-domain reset. */
    uint32_t sel = RCC_BDCR & BDCR_RTCSEL_Msk;
    if (sel != 0u && sel != BDCR_RTCSEL_LSE) {
        RCC_BDCR |= BDCR_VSWRST;
        RCC_BDCR &= ~BDCR_VSWRST;
    }

    /* LSEBYP/LSEEXT are writable only while the LSE is off. */
    RCC_BDCR &= ~BDCR_LSEON;
    if (!wait_bdcr(BDCR_LSERDY, 0u)) {
        return;
    }

    /* Bypass, analog mode (LSEEXT = 0): digital mode is not allowed with the RTC. */
    RCC_BDCR = (RCC_BDCR & ~BDCR_LSEEXT) | BDCR_LSEBYP;
    RCC_BDCR |= BDCR_LSEON;
    if (!wait_bdcr(BDCR_LSERDY, BDCR_LSERDY)) {
        return;                     /* no clock on OSC32_IN; leave RTC unclocked */
    }

    RCC_BDCR = (RCC_BDCR & ~BDCR_RTCSEL_Msk) | BDCR_RTCSEL_LSE;
    RCC_BDCR |= BDCR_RTCEN;
}
