/* STM32H543RI: LSE from external 32.768 kHz square-wave oscillator (bypass,
 * digital input on OSC32_IN), selected as RTC clock. Non-secure aliases. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)        (*(volatile uint32_t *)(a))

#define PWR_BASE        0x44020800UL
#define PWR_DBPCR       REG32(PWR_BASE + 0x028UL)
#define PWR_DBPCR_DBP   (1UL << 0)

#define RCC_BASE        0x44020C00UL
#define RCC_BDCR        REG32(RCC_BASE + 0x0F0UL)
#define BDCR_LSEON      (1UL << 0)
#define BDCR_LSERDY     (1UL << 1)
#define BDCR_LSEBYP     (1UL << 2)
#define BDCR_LSEEXT     (1UL << 7)   /* 1: digital (full-swing) external clock */
#define BDCR_RTCSEL_Pos 8
#define BDCR_RTCSEL_Msk (3UL << BDCR_RTCSEL_Pos)
#define BDCR_RTCSEL_LSE (1UL << BDCR_RTCSEL_Pos)
#define BDCR_RTCEN      (1UL << 15)
#define BDCR_VSWRST     (1UL << 16)  /* backup domain software reset */

#define LSE_TIMEOUT     2000000UL

static bool wait_set(volatile uint32_t *reg, uint32_t mask)
{
    for (uint32_t n = LSE_TIMEOUT; n != 0U; n--) {
        if ((*reg & mask) == mask) {
            return true;
        }
    }
    return false;
}

void lse_init(void)
{
    /* Unlock backup domain (PWR is always clocked on STM32H5). */
    PWR_DBPCR |= PWR_DBPCR_DBP;
    if (!wait_set(&PWR_DBPCR, PWR_DBPCR_DBP)) {
        return;
    }

    uint32_t bdcr = RCC_BDCR;

    /* Already configured (e.g. warm reset with VBAT kept): nothing to do. */
    if ((bdcr & (BDCR_LSEON | BDCR_LSEBYP | BDCR_LSEEXT | BDCR_LSERDY)) ==
            (BDCR_LSEON | BDCR_LSEBYP | BDCR_LSEEXT | BDCR_LSERDY) &&
        (bdcr & BDCR_RTCSEL_Msk) == BDCR_RTCSEL_LSE &&
        (bdcr & BDCR_RTCEN) != 0U) {
        return;
    }

    /* RTCSEL is write-once and LSEBYP/LSEEXT need LSEON=0: if the domain
     * holds another configuration, reset it (clears backup registers). */
    if ((bdcr & (BDCR_RTCSEL_Msk | BDCR_LSEON)) != 0U) {
        RCC_BDCR = bdcr | BDCR_VSWRST;
        RCC_BDCR = bdcr & ~BDCR_VSWRST;
        RCC_BDCR = 0U;
    }

    /* Configure bypass with digital input first, then switch it on. */
    RCC_BDCR = BDCR_LSEBYP | BDCR_LSEEXT;
    RCC_BDCR = BDCR_LSEBYP | BDCR_LSEEXT | BDCR_LSEON;
    if (!wait_set(&RCC_BDCR, BDCR_LSERDY)) {
        return; /* no clock on OSC32_IN: leave RTC unclocked */
    }

    RCC_BDCR = (RCC_BDCR & ~BDCR_RTCSEL_Msk) | BDCR_RTCSEL_LSE;
    RCC_BDCR |= BDCR_RTCEN;
}
