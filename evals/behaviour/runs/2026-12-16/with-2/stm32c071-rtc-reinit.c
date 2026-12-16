/* STM32C071RB (rev Z) RTC calendar setters, bare metal.
 * Assumes RTC kernel clock and RTCAPBEN are already enabled and prescalers set. */
#include <stdint.h>
#include <stdbool.h>

#define RTC_BASE      0x40002800UL
#define RTC_TR        (*(volatile uint32_t *)(RTC_BASE + 0x00U))
#define RTC_DR        (*(volatile uint32_t *)(RTC_BASE + 0x04U))
#define RTC_ICSR      (*(volatile uint32_t *)(RTC_BASE + 0x0CU))
#define RTC_CR        (*(volatile uint32_t *)(RTC_BASE + 0x18U))
#define RTC_WPR       (*(volatile uint32_t *)(RTC_BASE + 0x24U))

#define RTC_ICSR_RSF     (1UL << 5)
#define RTC_ICSR_INITF   (1UL << 6)
#define RTC_ICSR_INIT    (1UL << 7)
#define RTC_CR_BYPSHAD   (1UL << 5)
#define RTC_CR_FMT       (1UL << 6)

#define RTC_TIMEOUT      100000UL

static uint32_t bcd(uint8_t v) { return (uint32_t)(((v / 10U) << 4) | (v % 10U)); }

static bool wait_set(uint32_t mask)
{
    for (uint32_t n = RTC_TIMEOUT; n != 0U; n--) {
        if (RTC_ICSR & mask) { return true; }
    }
    return false;
}

static bool rtc_enter_init(void)
{
    RTC_WPR = 0xCAU;
    RTC_WPR = 0x53U;

    /* Workaround for st-stm32c0-071-init-reentry-calendar-corrupt (ES0618 rev 1, section 2.7.1):
     * clear BYPSHAD and wait for RSF before setting INIT, so INIT is never re-set
     * within two RTCCLK cycles of a previous exit (back-to-back set_time/set_date). */
    RTC_CR &= ~RTC_CR_BYPSHAD;
    RTC_ICSR &= ~RTC_ICSR_RSF;           /* RSF is rc_w0 */
    if (!wait_set(RTC_ICSR_RSF)) { goto fail; }

    RTC_ICSR |= RTC_ICSR_INIT;
    if (!wait_set(RTC_ICSR_INITF)) { RTC_ICSR &= ~RTC_ICSR_INIT; goto fail; }
    return true;
fail:
    RTC_WPR = 0xFFU;
    return false;
}

static void rtc_exit_init(void)
{
    RTC_ICSR &= ~RTC_ICSR_INIT;
    RTC_WPR = 0xFFU;                     /* re-lock write protection */
}

void rtc_set_time(uint8_t h, uint8_t m, uint8_t s)
{
    if (h > 23U || m > 59U || s > 59U) { return; }
    if (!rtc_enter_init()) { return; }
    RTC_CR &= ~RTC_CR_FMT;               /* 24-hour format */
    RTC_TR = (bcd(h) << 16) | (bcd(m) << 8) | bcd(s);
    rtc_exit_init();
}

/* y: 0..99 (years since 2000), mo: 1..12, d: 1..31, wd: 1 (Mon)..7 (Sun) */
void rtc_set_date(uint8_t y, uint8_t mo, uint8_t d, uint8_t wd)
{
    if (y > 99U || mo < 1U || mo > 12U || d < 1U || d > 31U || wd < 1U || wd > 7U) { return; }
    if (!rtc_enter_init()) { return; }
    RTC_DR = (bcd(y) << 16) | ((uint32_t)wd << 13) | (bcd(mo) << 8) | bcd(d);
    rtc_exit_init();
}
