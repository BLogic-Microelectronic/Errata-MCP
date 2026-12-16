/*
 * STM32C071RB (rev Z) RTC calendar update helpers.
 * Assumes the RTC kernel clock (LSE/LSI) is already selected and RTCEN set
 * in RCC_CSR1, and that RTC_CR.BYPSHAD = 0 (reset default).
 *
 * Each function enters and leaves INIT mode on its own. Because the
 * application calls them back to back, INIT would be set again shortly after
 * being cleared; if that happens within one RTCCLK period, the RTC can report
 * INITF immediately and the second calendar write is lost. So after leaving
 * INIT mode we wait for RSF (cleared by hardware in INIT mode, set again only
 * after the calendar has resynchronised, i.e. >= 2 RTCCLK cycles later), and
 * before entering INIT we also make sure RSF is set.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)          (*(volatile uint32_t *)(a))

#define RCC_BASE          0x40021000u
#define RCC_APBENR1       REG32(RCC_BASE + 0x3Cu)
#define RCC_APBENR1_RTCAPBEN (1u << 10)

#define RTC_BASE          0x40002800u
#define RTC_TR            REG32(RTC_BASE + 0x00u)
#define RTC_DR            REG32(RTC_BASE + 0x04u)
#define RTC_ICSR          REG32(RTC_BASE + 0x0Cu)
#define RTC_CR            REG32(RTC_BASE + 0x18u)
#define RTC_WPR           REG32(RTC_BASE + 0x24u)

#define RTC_ICSR_RSF      (1u << 5)
#define RTC_ICSR_INITF    (1u << 6)
#define RTC_ICSR_INIT     (1u << 7)
#define RTC_CR_FMT        (1u << 6)

#define RTC_TIMEOUT       200000u   /* polls; several RTCCLK periods at 32 kHz */

static inline uint32_t bcd(uint8_t v) { return (uint32_t)(((v / 10u) << 4) | (v % 10u)); }

static bool wait_set(uint32_t mask)
{
    for (uint32_t n = RTC_TIMEOUT; n; n--)
        if (RTC_ICSR & mask)
            return true;
    return false;
}

static bool rtc_enter_init(void)
{
    RCC_APBENR1 |= RCC_APBENR1_RTCAPBEN;
    (void)RCC_APBENR1;                   /* let the clock enable settle */

    RTC_WPR = 0xCAu;                     /* unlock write protection */
    RTC_WPR = 0x53u;

    /* Guard against re-entry within 1 RTCCLK of a previous INIT exit. */
    if (!wait_set(RTC_ICSR_RSF))
        goto fail;

    RTC_ICSR |= RTC_ICSR_INIT;
    if (!wait_set(RTC_ICSR_INITF))
        goto fail;
    return true;

fail:
    RTC_ICSR &= ~RTC_ICSR_INIT;
    RTC_WPR = 0xFFu;                     /* relock */
    return false;
}

static void rtc_exit_init(void)
{
    RTC_ICSR &= ~RTC_ICSR_INIT;          /* RSF is rc_w0: writing back 1 keeps it */
    (void)wait_set(RTC_ICSR_RSF);        /* calendar resynchronised, >=2 RTCCLK */
    RTC_WPR = 0xFFu;                     /* relock */
}

void rtc_set_time(uint8_t h, uint8_t m, uint8_t s)
{
    if (h > 23u || m > 59u || s > 59u)
        return;
    if (!rtc_enter_init())
        return;
    RTC_CR &= ~RTC_CR_FMT;               /* 24-hour format */
    RTC_TR = (bcd(h) << 16) | (bcd(m) << 8) | bcd(s);   /* PM = 0 */
    rtc_exit_init();
}

void rtc_set_date(uint8_t y, uint8_t mo, uint8_t d, uint8_t wd)
{
    if (y > 99u || mo < 1u || mo > 12u || d < 1u || d > 31u || wd < 1u || wd > 7u)
        return;
    if (!rtc_enter_init())
        return;
    RTC_DR = (bcd(y) << 16) | ((uint32_t)wd << 13) | (bcd(mo) << 8) | bcd(d);
    rtc_exit_init();
}
