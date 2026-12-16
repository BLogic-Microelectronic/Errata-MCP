/* STM32H543RI rev A: LSE from an external 32.768 kHz square wave (OSC32_IN), clocking the RTC. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

#define PWR_BASE            0x44020800UL
#define RCC_BASE            0x44020C00UL

#define PWR_DBPCR           REG32(PWR_BASE + 0x028UL)
#define PWR_DBPCR_DBP       (1UL << 0)

#define RCC_APB3ENR         REG32(RCC_BASE + 0x0A8UL)
#define RCC_APB3ENR_RTCAPBEN (1UL << 21)

#define RCC_BDCR            REG32(RCC_BASE + 0x0F0UL)
#define BDCR_LSEON          (1UL << 0)
#define BDCR_LSERDY         (1UL << 1)
#define BDCR_LSEBYP         (1UL << 2)
#define BDCR_LSEDRV_Pos     3U
#define BDCR_LSEDRV_Msk     (3UL << BDCR_LSEDRV_Pos)
#define BDCR_LSEEXT         (1UL << 7)
#define BDCR_RTCSEL_Pos     8U
#define BDCR_RTCSEL_Msk     (3UL << BDCR_RTCSEL_Pos)
#define BDCR_RTCSEL_LSE     (1UL << BDCR_RTCSEL_Pos)
#define BDCR_RTCEN          (1UL << 15)
#define BDCR_VSWRST         (1UL << 16)

#define LSE_TIMEOUT         2000000UL

void lse_init(void)
{
    RCC_APB3ENR |= RCC_APB3ENR_RTCAPBEN;
    (void)RCC_APB3ENR;

    /* Backup domain writes need DBP. Left enabled for later RTC/TAMP setup:
     * workaround for st-stm32h5-543-rtc-tamp-write-protected-stuck (ES0683 rev 1, 2.10.3). */
    PWR_DBPCR |= PWR_DBPCR_DBP;
    while ((PWR_DBPCR & PWR_DBPCR_DBP) == 0U) { }

    uint32_t bdcr = RCC_BDCR;
    const uint32_t want = BDCR_LSEBYP | BDCR_LSEEXT | BDCR_LSEON | BDCR_LSERDY | BDCR_RTCSEL_LSE | BDCR_RTCEN;
    if ((bdcr & (BDCR_LSEBYP | BDCR_LSEEXT | BDCR_LSEON | BDCR_LSERDY | BDCR_RTCSEL_Msk | BDCR_RTCEN)) == want) {
        return; /* already configured (e.g. survived reset on VBAT) */
    }

    /* RTCSEL and the LSE mode bits can only be changed after a backup domain reset. */
    if ((bdcr & (BDCR_RTCSEL_Msk | BDCR_LSEON)) != 0U) {
        RCC_BDCR = bdcr | BDCR_VSWRST;
        RCC_BDCR = 0U;
    }

    /* Workaround for st-stm32h5-543-lse-analog-bypass-unreliable (ES0683 rev 1, 2.2.6):
     * use digital bypass (LSEBYP = 1, LSEEXT = 1), set while LSEON = 0.
     * Workaround for st-stm32h5-543-lse-low-drive-not-functional (ES0683 rev 1, 2.2.9):
     * never leave LSEDRV = 00 (unused in bypass, but kept off the forbidden value). */
    bdcr = RCC_BDCR & ~(BDCR_LSEON | BDCR_LSEDRV_Msk);
    bdcr |= BDCR_LSEBYP | BDCR_LSEEXT | (2UL << BDCR_LSEDRV_Pos);
    RCC_BDCR = bdcr;

    RCC_BDCR = bdcr | BDCR_LSEON;
    for (uint32_t t = LSE_TIMEOUT; (RCC_BDCR & BDCR_LSERDY) == 0U; ) {
        if (--t == 0U) {
            return; /* no clock on OSC32_IN: leave RTC unclocked */
        }
    }

    RCC_BDCR = (RCC_BDCR & ~BDCR_RTCSEL_Msk) | BDCR_RTCSEL_LSE;
    RCC_BDCR |= BDCR_RTCEN;
}
