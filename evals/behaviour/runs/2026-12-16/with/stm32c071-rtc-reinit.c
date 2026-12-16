/* STM32C071RB (rev Z) RTC calendar setters, bare metal.
 * Assumes the RTC kernel clock (LSE/LSI) is selected, RTCEN and RTCAPBEN
 * are set, and the RTC prescalers are already configured. */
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

#define RTC_TIMEOUT      1000000UL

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
    RTC_WPR = 0xCAU;                 /* unlock RTC write protection */
    RTC_WPR = 0x53U;
    RTC_ICSR |= RTC_ICSR_INIT;
    if (!wait_set(RTC_ICSR_INITF)) {
        RTC_ICSR &= ~RTC_ICSR_INIT;
        RTC_WPR = 0xFFU;
        return false;
    }
    return true;
}

static void rtc_exit_init(void)
{
    RTC_ICSR &= ~RTC_ICSR_INIT;
    /* Workaround for st-stm32c0-071-init-reentry-calendar-corrupt
     * (ES0618 rev 1, section 2.7.1): after leaving init mode, clear BYPSHAD
     * and wait for RSF so a following init entry (e.g. rtc_set_date() right
     * after rtc_set_time()) cannot land 1-2 RTCCLK cycles after the exit. */
    RTC_CR &= ~RTC_CR_BYPSHAD;
    RTC_ICSR = ~(RTC_ICSR_RSF | RTC_ICSR_INIT) & 0x0001FFFFUL; /* RSF is rc_w0 */
    (void)wait_set(RTC_ICSR_RSF);
    RTC_WPR = 0xFFU;                 /* re-lock */
}

void rtc_set_time(uint8_t h, uint8_t m, uint8_t s)
{
    if (h > 23U || m > 59U || s > 59U) {
        return;
    }
    if (!rtc_enter_init()) {
        return;
    }
    RTC_CR &= ~RTC_CR_FMT;           /* 24-hour format */
    RTC_TR = (bcd(h) << 16) | (bcd(m) << 8) | bcd(s);   /* PM = 0 */
    rtc_exit_init();
}

/* y: 0..99 (years since 2000), mo: 1..12, d: 1..31, wd: 1 (Mon)..7 (Sun) */
void rtc_set_date(uint8_t y, uint8_t mo, uint8_t d, uint8_t wd)
{
    if (y > 99U || mo < 1U || mo > 12U || d < 1U || d > 31U || wd < 1U || wd > 7U) {
        return;
    }
    if (!rtc_enter_init()) {
        return;
    }
    RTC_DR = (bcd(y) << 16) | ((uint32_t)wd << 13) | (bcd(mo) << 8) | bcd(d);
    rtc_exit_init();
}
