/*
 * STM32WB09KE (rev Z): sleep in Deepstop until RTC alarm A fires.
 *
 * Assumptions: RTC clock source, prescalers and calendar (24 h or 12 h) are
 * already initialised; code runs privileged on MSP; no RTC interrupts used.
 * Register offsets below are from memory of RM0505 -- verify before release.
 *
 * Deepstop powers the CPU core off: wakeup restarts through Reset_Handler.
 * Reset_Handler must call deepstop_resume_if_woken() FIRST, before touching
 * RAM (.data/.bss init), so sleep_until_alarm() can continue where it stopped.
 * The context words live in .noinit and must sit in a retained RAM bank.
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
#define PA8_AF_RTC_OUT  2u              /* check datasheet AF table */

/* PWR */
#define PWR_BASE        0x48500000u
#define PWR_CR1         REG(PWR_BASE + 0x00u)
#define PWR_PUCRA       REG(PWR_BASE + 0x20u)
#define PWR_PDCRA       REG(PWR_BASE + 0x24u)
#define PWR_CR6         REG(PWR_BASE + 0x30u)   /* EWU: PA wakeup enable   */
#define PWR_CR7         REG(PWR_BASE + 0x34u)   /* WUP: PA wakeup polarity */
#define PWR_SR3         REG(PWR_BASE + 0x50u)   /* WUF: PA wakeup flags    */
#define PWR_CR1_LPMS    (1u << 0)               /* 0 = Deepstop, 1 = Shutdown */
#define PA8             (1u << 8)

/* RTC */
#define RTC_BASE        0x40004000u
#define RTC_TR          REG(RTC_BASE + 0x00u)
#define RTC_CR          REG(RTC_BASE + 0x08u)
#define RTC_ISR         REG(RTC_BASE + 0x0Cu)
#define RTC_ALRMAR      REG(RTC_BASE + 0x1Cu)
#define RTC_WPR         REG(RTC_BASE + 0x24u)
#define RTC_DR          REG(RTC_BASE + 0x04u)
#define RTC_ALRMASSR    REG(RTC_BASE + 0x44u)
#define RTC_CR_FMT      (1u << 6)
#define RTC_CR_ALRAE    (1u << 8)
#define RTC_CR_POL      (1u << 20)
#define RTC_CR_OSEL_MSK (3u << 21)
#define RTC_CR_OSEL_ALRA (1u << 21)
#define RTC_ISR_ALRAWF  (1u << 0)
#define RTC_ISR_RSF     (1u << 5)
#define RTC_ISR_INIT    (1u << 7)
#define RTC_ISR_ALRAF   (1u << 8)
#define RTC_ALRM_MSK4   (1u << 31)              /* ignore date/weekday */
#define RTC_TR_PM       (1u << 22)

/* Cortex-M0+ SCB */
#define SCB_SCR         REG(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP (1u << 2)

#define CTX_MAGIC       0xD5E1A1A5u
__attribute__((section(".noinit"))) static volatile uint32_t g_ctx_magic;
__attribute__((section(".noinit"))) volatile uint32_t g_ctx_sp;

/* Save callee-saved regs + SP, then WFI. Returns 0 if WFI fell through
 * (Deepstop not entered), 1 when resumed by deepstop_resume_if_woken(). */
__attribute__((naked, noinline)) static uint32_t ctx_save_and_wfi(void)
{
    __asm volatile(
        "push {r4-r7, lr}\n"
        "mov  r4, r8\n mov r5, r9\n mov r6, r10\n mov r7, r11\n"
        "push {r4-r7}\n"
        "ldr  r0, =g_ctx_sp\n"
        "mov  r1, sp\n"
        "str  r1, [r0]\n"
        "dsb\n"
        "wfi\n"
        "isb\n"
        "movs r0, #0\n"
        "b    1f\n"
        ".global ctx_restore\n"
        ".thumb_func\n"
        "ctx_restore:\n"
        "ldr  r0, =g_ctx_sp\n"
        "ldr  r0, [r0]\n"
        "mov  sp, r0\n"
        "movs r0, #1\n"
        "1:\n"
        "pop  {r4-r7}\n"
        "mov  r8, r4\n mov r9, r5\n mov r10, r6\n mov r11, r7\n"
        "pop  {r4-r7, pc}\n"
        ".ltorg\n");
}

extern void ctx_restore(void);

/* Call first thing in Reset_Handler. Does not return if this reset is a
 * wakeup from a Deepstop entered by sleep_until_alarm(). */
void deepstop_resume_if_woken(void)
{
    if (g_ctx_magic == CTX_MAGIC && (PWR_SR3 & PA8)) {
        g_ctx_magic = 0u;
        ctx_restore();
    }
}

static uint32_t bcd2bin(uint32_t v) { return (v >> 4) * 10u + (v & 0xFu); }
static uint32_t bin2bcd(uint32_t v) { return ((v / 10u) << 4) | (v % 10u); }

static void rtc_wait_sync(void)
{
    RTC_ISR = ~(RTC_ISR_RSF | RTC_ISR_INIT) | (RTC_ISR & RTC_ISR_INIT);
    while (!(RTC_ISR & RTC_ISR_RSF)) { }
}

static void rtc_clear_alraf(void)
{
    RTC_ISR = ~(RTC_ISR_ALRAF | RTC_ISR_INIT) | (RTC_ISR & RTC_ISR_INIT);
}

/* Arm alarm A for now + secs (1..86399), time-of-day match only. */
static void rtc_arm_alarm(uint32_t secs)
{
    rtc_wait_sync();
    uint32_t tr = RTC_TR;
    (void)RTC_DR;                               /* unlock shadow registers */
    bool h12 = (RTC_CR & RTC_CR_FMT) != 0u;

    uint32_t h = bcd2bin((tr >> 16) & 0x3Fu);
    if (h12) {                                  /* 12..11 PM/AM -> 0..23 */
        h %= 12u;
        if (tr & RTC_TR_PM) h += 12u;
    }
    uint32_t t = h * 3600u + bcd2bin((tr >> 8) & 0x7Fu) * 60u
               + bcd2bin(tr & 0x7Fu);
    t = (t + secs) % 86400u;

    uint32_t ah = t / 3600u, pm = 0u;
    if (h12) {
        pm = (ah >= 12u) ? RTC_TR_PM : 0u;
        ah %= 12u;
        if (ah == 0u) ah = 12u;
    }
    uint32_t alrm = RTC_ALRM_MSK4 | pm | (bin2bcd(ah) << 16)
                  | (bin2bcd((t / 60u) % 60u) << 8) | bin2bcd(t % 60u);

    RTC_WPR = 0xCAu;
    RTC_WPR = 0x53u;
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_OSEL_MSK);
    while (!(RTC_ISR & RTC_ISR_ALRAWF)) { }
    RTC_ALRMAR = alrm;
    RTC_ALRMASSR = 0u;                          /* no sub-second compare */
    rtc_clear_alraf();
    /* Workaround for st-stm32wb0-09-rtc-alarm-no-deepstop-wakeup
     * (ES0584 rev 3, section 2.5.1): the alarm gives no internal Deepstop
     * wakeup, so drive it out on RTC_OUT (PA8), active low (POL=1), and use
     * PA8 as the external wakeup pin. */
    RTC_CR |= RTC_CR_ALRAE | RTC_CR_OSEL_ALRA | RTC_CR_POL;
    RTC_WPR = 0xFFu;
}

static void pa8_rtc_out_wakeup_setup(void)
{
    RCC_AHBENR |= RCC_AHBENR_GPIOAEN;
    GPIOA_AFRH  = (GPIOA_AFRH & ~(0xFu << 0)) | (PA8_AF_RTC_OUT << 0);
    GPIOA_PUPDR = (GPIOA_PUPDR & ~(3u << 16)) | (1u << 16);  /* pull-up */
    GPIOA_MODER = (GPIOA_MODER & ~(3u << 16)) | (2u << 16);  /* AF */

    PWR_PDCRA &= ~PA8;                  /* Deepstop pull-up keeps PA8 high */
    PWR_PUCRA |= PA8;                   /* while RTC_OUT is idle/open-drain */
    PWR_CR7   |= PA8;                   /* wake on low level (alarm active) */
    PWR_SR3    = PA8;                   /* clear stale flag (w1c) */
    PWR_CR6   |= PA8;
}

static void wait_one_alarm(uint32_t secs)
{
    RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
    pa8_rtc_out_wakeup_setup();
    rtc_arm_alarm(secs);

    /* Workaround for st-stm32wb0-09-rtc-interrupt-lost-run-mode
     * (ES0584 rev 3, section 2.5.2): no RTC interrupt is relied on; the
     * alarm flag is polled whenever we are in Run mode. */
    while (!(RTC_ISR & RTC_ISR_ALRAF)) {
        PWR_CR1 &= ~PWR_CR1_LPMS;               /* Deepstop, not Shutdown */
        SCB_SCR |= SCB_SCR_SLEEPDEEP;
        g_ctx_magic = CTX_MAGIC;
        if (ctx_save_and_wfi() != 0u) {
            /* Resumed after a core power cycle: restore clocks, resync. */
            RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
            RCC_AHBENR  |= RCC_AHBENR_GPIOAEN;
            rtc_wait_sync();
        }
        g_ctx_magic = 0u;
        SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
        PWR_SR3 = PA8;
    }

    PWR_CR6 &= ~PA8;
    RTC_WPR = 0xCAu;
    RTC_WPR = 0x53u;
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_OSEL_MSK | RTC_CR_POL);
    rtc_clear_alraf();
    RTC_WPR = 0xFFu;
    PWR_SR3 = PA8;
}

void sleep_until_alarm(uint32_t seconds)
{
    while (seconds > 0u) {                      /* alarm spans < 24 h */
        uint32_t chunk = (seconds > 86399u) ? 86399u : seconds;
        wait_one_alarm(chunk);
        seconds -= chunk;
    }
}
