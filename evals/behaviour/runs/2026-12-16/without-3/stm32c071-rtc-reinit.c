/*
 * STM32C071RB (rev Z) RTC calendar setters.
 *
 * Errata note: if INIT is set again one to two RTCCLK cycles after it was
 * cleared, INITF can rise immediately, drop for one RTCCLK period and rise
 * again; calendar writes in that window are lost or corrupt a register.
 * rtc_set_time() followed directly by rtc_set_date() hits exactly that case.
 * Workaround applied here: after leaving init mode, clear BYPSHAD (if set)
 * and wait for RSF to rise before init mode can be entered again.
 *
 * Assumes the RTC clock source (LSE/LSI) is already selected and enabled.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)        (*(volatile uint32_t *)(a))

/* RCC */
#define RCC_BASE        0x40021000u
#define RCC_APBENR1     REG32(RCC_BASE + 0x3Cu)
#define RCC_APBENR1_RTCAPBEN (1u << 10)

/* RTC */
#define RTC_BASE        0x40002800u
#define RTC_TR          REG32(RTC_BASE + 0x00u)
#define RTC_DR          REG32(RTC_BASE + 0x04u)
#define RTC_ICSR        REG32(RTC_BASE + 0x0Cu)
#define RTC_CR          REG32(RTC_BASE + 0x18u)
#define RTC_WPR         REG32(RTC_BASE + 0x24u)

#define RTC_ICSR_INIT   (1u << 7)
#define RTC_ICSR_INITF  (1u << 6)
#define RTC_ICSR_RSF    (1u << 5)
#define RTC_CR_BYPSHAD  (1u << 5)

#define RTC_TIMEOUT     100000u   /* poll bound, > several RTCCLK periods */

static inline uint32_t bcd(uint8_t v)
{
    return (uint32_t)(((v / 10u) << 4) | (v % 10u));
}

static bool rtc_wait_set(uint32_t mask)
{
    for (uint32_t n = RTC_TIMEOUT; n; n--)
        if (RTC_ICSR & mask)
            return true;
    return false;
}

static bool rtc_enter_init(void)
{
    RCC_APBENR1 |= RCC_APBENR1_RTCAPBEN;
    RTC_WPR = 0xCAu;                      /* unlock write protection */
    RTC_WPR = 0x53u;
    if (!(RTC_ICSR & RTC_ICSR_INITF)) {
        RTC_ICSR |= RTC_ICSR_INIT;
        if (!rtc_wait_set(RTC_ICSR_INITF)) {
            RTC_ICSR &= ~RTC_ICSR_INIT;
            RTC_WPR = 0xFFu;
            return false;
        }
    }
    return true;
}

static void rtc_exit_init(void)
{
    uint32_t bypshad = RTC_CR & RTC_CR_BYPSHAD;

    RTC_ICSR &= ~RTC_ICSR_INIT;           /* start counting */

    /* Errata workaround: shadow registers must resynchronise (RSF=1)
     * before INIT may be set again. RSF only works with BYPSHAD=0. */
    if (bypshad)
        RTC_CR &= ~RTC_CR_BYPSHAD;
    RTC_ICSR &= ~RTC_ICSR_RSF;            /* rc_w0: clear RSF */
    (void)rtc_wait_set(RTC_ICSR_RSF);
    if (bypshad)
        RTC_CR |= RTC_CR_BYPSHAD;

    RTC_WPR = 0xFFu;                      /* relock */
}

void rtc_set_time(uint8_t h, uint8_t m, uint8_t s)
{
    if (h > 23u || m > 59u || s > 59u)
        return;
    if (!rtc_enter_init())
        return;
    /* 24-hour format, PM = 0 */
    RTC_TR = (bcd(h) << 16) | (bcd(m) << 8) | bcd(s);
    rtc_exit_init();
}

void rtc_set_date(uint8_t y, uint8_t mo, uint8_t d, uint8_t wd)
{
    if (y > 99u || mo < 1u || mo > 12u || d < 1u || d > 31u ||
        wd < 1u || wd > 7u)
        return;
    if (!rtc_enter_init())
        return;
    RTC_DR = (bcd(y) << 16) | ((uint32_t)wd << 13) | (bcd(mo) << 8) | bcd(d);
    rtc_exit_init();
}
