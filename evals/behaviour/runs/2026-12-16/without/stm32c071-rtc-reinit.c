/* STM32C071RB (rev Z) RTC calendar setters, bare metal.
 * Assumes the RTC kernel clock (LSE/LSI) is selected, RTCEN is set and the
 * RTC APB clock is enabled by the startup code.
 *
 * Errata note (consecutive INIT mode entry): if INIT is set again within
 * ~2 RTCCLK cycles after being cleared, INITF may assert immediately and the
 * calendar write can be lost. rtc_set_time() followed by rtc_set_date()
 * hits exactly that case, so each exit from init mode waits for RSF
 * (shadow registers resynchronised, BYPSHAD cleared) before returning.
 */
#include <stdint.h>
#include <stdbool.h>

#define RTC_BASE      0x40002800UL
#define RTC_TR        (*(volatile uint32_t *)(RTC_BASE + 0x00U))
#define RTC_DR        (*(volatile uint32_t *)(RTC_BASE + 0x04U))
#define RTC_ICSR      (*(volatile uint32_t *)(RTC_BASE + 0x0CU))
#define RTC_CR        (*(volatile uint32_t *)(RTC_BASE + 0x18U))
#define RTC_WPR       (*(volatile uint32_t *)(RTC_BASE + 0x24U))

#define RTC_ICSR_RSF    (1UL << 5)
#define RTC_ICSR_INITF  (1UL << 6)
#define RTC_ICSR_INIT   (1UL << 7)
#define RTC_CR_BYPSHAD  (1UL << 5)
#define RTC_CR_FMT      (1UL << 6)

#define RTC_TIMEOUT     200000UL   /* loop bound, >> 2 RTCCLK at 32 kHz */

static uint32_t bcd(uint8_t v) { return (uint32_t)(((v / 10U) << 4) | (v % 10U)); }

static bool wait_set(uint32_t mask)
{
    for (uint32_t n = RTC_TIMEOUT; n != 0U; n--) {
        if ((RTC_ICSR & mask) != 0U) {
            return true;
        }
    }
    return false;
}

static bool rtc_enter_init(void)
{
    RTC_WPR = 0xCAU;
    RTC_WPR = 0x53U;
    RTC_ICSR |= RTC_ICSR_INIT;
    return wait_set(RTC_ICSR_INITF);
}

static void rtc_exit_init(void)
{
    RTC_CR &= ~RTC_CR_BYPSHAD;          /* RSF only works with shadow regs */
    RTC_ICSR &= ~RTC_ICSR_RSF;          /* rc_w0: clear stale RSF          */
    RTC_ICSR &= ~RTC_ICSR_INIT;         /* start counting                  */
    (void)wait_set(RTC_ICSR_RSF);       /* errata: sync before next INIT   */
    RTC_WPR = 0xFFU;                    /* re-lock                          */
}

void rtc_set_time(uint8_t h, uint8_t m, uint8_t s)
{
    if (h > 23U || m > 59U || s > 59U) {
        return;
    }
    if (rtc_enter_init()) {
        RTC_CR &= ~RTC_CR_FMT;          /* 24-hour format */
        RTC_TR = (bcd(h) << 16) | (bcd(m) << 8) | bcd(s);
    }
    rtc_exit_init();
}

void rtc_set_date(uint8_t y, uint8_t mo, uint8_t d, uint8_t wd)
{
    if (y > 99U || mo < 1U || mo > 12U || d < 1U || d > 31U || wd < 1U || wd > 7U) {
        return;
    }
    if (rtc_enter_init()) {
        RTC_DR = (bcd(y) << 16) | ((uint32_t)wd << 13) | (bcd(mo) << 8) | bcd(d);
    }
    rtc_exit_init();
}
