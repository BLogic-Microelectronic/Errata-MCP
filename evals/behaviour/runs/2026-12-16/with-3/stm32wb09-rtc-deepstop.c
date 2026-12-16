/*
 * STM32WB09KE (rev Z): sleep in Deepstop until RTC alarm A fires.
 *
 * Assumptions: RTC already clocked from LSE/LSI (kept running in Deepstop),
 * calendar initialised in 24-hour format. On STM32WB0 the core domain is
 * powered off in Deepstop: the startup / low-power context-restore code must
 * resume execution after the WFI in deepstop_enter() (override it if your
 * platform provides its own save/restore entry point).
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* RCC */
#define RCC_BASE        0x48400000u
#define RCC_AHBENR      REG(RCC_BASE + 0x50u)
#define RCC_APB0ENR     REG(RCC_BASE + 0x54u)
#define RCC_AHBENR_GPIOAEN  (1u << 2)
#define RCC_APB0ENR_RTCEN   (1u << 12)

/* GPIOA */
#define GPIOA_BASE      0x48000000u
#define GPIOA_MODER     REG(GPIOA_BASE + 0x00u)
#define GPIOA_PUPDR     REG(GPIOA_BASE + 0x0Cu)
#define GPIOA_AFRH      REG(GPIOA_BASE + 0x24u)
#define PA8_AF_RTC_OUT  0u              /* RTC_OUT alternate function on PA8 (datasheet AF table) */

/* PWR */
#define PWR_BASE        0x48500000u
#define PWR_CR1         REG(PWR_BASE + 0x00u)
#define PWR_PUCRA       REG(PWR_BASE + 0x20u)
#define PWR_PDCRA       REG(PWR_BASE + 0x24u)
#define PWR_CR6         REG(PWR_BASE + 0x30u)   /* wakeup enable, port A  */
#define PWR_CR7         REG(PWR_BASE + 0x34u)   /* wakeup polarity, port A (1 = low) */
#define PWR_SR3         REG(PWR_BASE + 0x38u)   /* wakeup flags, port A (w1c) */
#define PWR_CR1_LPMS    (1u << 0)               /* 0 = Deepstop, 1 = Shutdown */
#define PWR_CR1_APC     (1u << 4)               /* apply PUCRx/PDCRx in low power */
#define PA8             (1u << 8)

/* RTC */
#define RTC_BASE        0x40004000u
#define RTC_TR          REG(RTC_BASE + 0x00u)
#define RTC_DR          REG(RTC_BASE + 0x04u)
#define RTC_CR          REG(RTC_BASE + 0x08u)
#define RTC_ISR         REG(RTC_BASE + 0x0Cu)
#define RTC_ALRMAR      REG(RTC_BASE + 0x1Cu)
#define RTC_WPR         REG(RTC_BASE + 0x24u)
#define RTC_ALRMASSR    REG(RTC_BASE + 0x44u)
#define RTC_CR_ALRAE    (1u << 8)
#define RTC_CR_POL      (1u << 20)              /* output active low */
#define RTC_CR_OSEL_A   (1u << 21)              /* OSEL = 01: alarm A on RTC_OUT */
#define RTC_CR_OSEL_MSK (3u << 21)
#define RTC_ISR_ALRAWF  (1u << 0)
#define RTC_ISR_RSF     (1u << 5)
#define RTC_ISR_INIT    (1u << 7)
#define RTC_ISR_ALRAF   (1u << 8)
#define RTC_ALRMAR_MSK4 (1u << 31)              /* ignore date/weekday */

/* Cortex-M0+ SCB */
#define SCB_SCR         REG(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP (1u << 2)

#define SECONDS_PER_DAY 86400u
#define MAX_CHUNK_S     (SECONDS_PER_DAY - 1u)  /* date-masked alarm covers < 24 h */

static inline uint32_t bcd2bin(uint32_t v) { return (v >> 4) * 10u + (v & 0xFu); }
static inline uint32_t bin2bcd(uint32_t v) { return ((v / 10u) << 4) | (v % 10u); }

/* Clear rc_w0 flags in RTC_ISR without touching INIT. */
static inline void rtc_isr_clear(uint32_t flags)
{
    RTC_ISR = (~(flags | RTC_ISR_INIT)) | (RTC_ISR & RTC_ISR_INIT);
}

static uint32_t rtc_now_seconds(void)
{
    rtc_isr_clear(RTC_ISR_RSF);                 /* shadow regs stale after Deepstop */
    while ((RTC_ISR & RTC_ISR_RSF) == 0u) { }
    uint32_t tr = RTC_TR;
    (void)RTC_DR;                               /* unlock shadow registers */
    return bcd2bin((tr >> 16) & 0x3Fu) * 3600u +
           bcd2bin((tr >> 8) & 0x7Fu) * 60u +
           bcd2bin(tr & 0x7Fu);
}

__attribute__((weak)) void deepstop_enter(void)
{
    __asm volatile ("dsb" ::: "memory");
    __asm volatile ("wfi");
    __asm volatile ("isb" ::: "memory");
}

static void pa8_wakeup_setup(void)
{
    RCC_AHBENR |= RCC_AHBENR_GPIOAEN;
    (void)RCC_AHBENR;

    /* PA8 = AF (RTC_OUT), pull-up so an open-drain active-low output works. */
    GPIOA_AFRH  = (GPIOA_AFRH & ~(0xFu << 0)) | (PA8_AF_RTC_OUT << 0);
    GPIOA_PUPDR = (GPIOA_PUPDR & ~(3u << 16)) | (1u << 16);
    GPIOA_MODER = (GPIOA_MODER & ~(3u << 16)) | (2u << 16);

    PWR_PDCRA &= ~PA8;
    PWR_PUCRA |= PA8;
    PWR_CR1   |= PWR_CR1_APC;

    PWR_CR7 |= PA8;                             /* wake on low level */
    PWR_SR3  = PA8;                             /* clear stale flag */
    PWR_CR6 |= PA8;                             /* enable PA8 as Deepstop wakeup source */
}

static void rtc_alarm_arm(uint32_t delta_s)
{
    uint32_t t = (rtc_now_seconds() + delta_s) % SECONDS_PER_DAY;
    uint32_t alrm = RTC_ALRMAR_MSK4 |
                    (bin2bcd(t / 3600u) << 16) |
                    (bin2bcd((t / 60u) % 60u) << 8) |
                    bin2bcd(t % 60u);

    RTC_WPR = 0xCAu;
    RTC_WPR = 0x53u;
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_OSEL_MSK);
    while ((RTC_ISR & RTC_ISR_ALRAWF) == 0u) { }
    RTC_ALRMAR   = alrm;
    RTC_ALRMASSR = 0u;                          /* sub-seconds not compared */
    rtc_isr_clear(RTC_ISR_ALRAF);
    /* Workaround for st-stm32wb0-09-rtc-alarm-no-deepstop-wakeup (ES0584 rev 3, 2.5.1):
     * the alarm cannot wake Deepstop internally, so drive it out on RTC_OUT/PA8. */
    RTC_CR |= RTC_CR_ALRAE | RTC_CR_OSEL_A | RTC_CR_POL;
    RTC_WPR = 0xFFu;
}

static void rtc_alarm_disarm(void)
{
    RTC_WPR = 0xCAu;
    RTC_WPR = 0x53u;
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_OSEL_MSK | RTC_CR_POL);
    rtc_isr_clear(RTC_ISR_ALRAF);
    RTC_WPR = 0xFFu;
}

void sleep_until_alarm(uint32_t seconds)
{
    if (seconds == 0u) {
        return;
    }

    RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
    (void)RCC_APB0ENR;
    pa8_wakeup_setup();

    while (seconds != 0u) {
        uint32_t chunk = (seconds > MAX_CHUNK_S) ? MAX_CHUNK_S : seconds;

        rtc_alarm_arm(chunk);

        /* Workaround for st-stm32wb0-09-rtc-interrupt-lost-run-mode (ES0584 rev 3, 2.5.2):
         * no RTC interrupt is used; ALRAF is polled, and any other wakeup re-enters Deepstop. */
        while ((RTC_ISR & RTC_ISR_ALRAF) == 0u) {
            PWR_SR3  = PA8;
            PWR_CR1 &= ~PWR_CR1_LPMS;           /* Deepstop, not Shutdown */
            SCB_SCR |= SCB_SCR_SLEEPDEEP;
            if ((RTC_ISR & RTC_ISR_ALRAF) == 0u) {
                deepstop_enter();
            }
            SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
        }

        rtc_alarm_disarm();
        PWR_SR3 = PA8;
        seconds -= chunk;
    }

    PWR_CR6 &= ~PA8;
}
