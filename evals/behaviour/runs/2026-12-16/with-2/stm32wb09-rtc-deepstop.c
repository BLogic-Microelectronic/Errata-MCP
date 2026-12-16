/*
 * STM32WB09KE (silicon rev Z): sleep in Deepstop until RTC alarm A fires.
 *
 * Assumptions (done once at boot by the caller):
 *  - RTC calendar initialised, clocked from LSE or LSI with a 1 Hz ck_spre,
 *    24 h format, and that slow clock left running in Deepstop.
 *  - Reset_Handler calls deepstop_resume_if_pending() before .data/.bss init
 *    and before touching the stack contents: on the WB0, Deepstop powers off
 *    the core domain, so the CPU restarts from the reset vector and the
 *    context saved here (in retained SRAM) must be restored.
 *
 * Errata handled (ES0584 rev 3):
 *  - st-stm32wb0-09-rtc-alarm-no-deepstop-wakeup: alarm A cannot wake Deepstop
 *    internally -> alarm is output on PA8 (RTC_OUT) and PA8 is the wakeup pin.
 *  - st-stm32wb0-09-rtc-interrupt-lost-run-mode: RTC interrupts may be lost in
 *    Run mode -> no RTC interrupt is used, RTC_ISR.ALRAF is polled.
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

/* PWR */
#define PWR_BASE        0x48500000u
#define PWR_CR1         REG(PWR_BASE + 0x00u)
#define PWR_PUCRA       REG(PWR_BASE + 0x20u)
#define PWR_PDCRA       REG(PWR_BASE + 0x24u)
#define PWR_CR6         REG(PWR_BASE + 0x30u)   /* PAx wakeup enable   */
#define PWR_CR7         REG(PWR_BASE + 0x34u)   /* PAx wakeup polarity (1 = low) */
#define PWR_SR3         REG(PWR_BASE + 0x38u)   /* PAx wakeup flags, w1c */
#define PWR_CR1_LPMS    (1u << 0)               /* 0 = Deepstop, 1 = Shutdown */
#define PA8             (1u << 8)

/* GPIOA */
#define GPIOA_BASE      0x48000000u
#define GPIOA_MODER     REG(GPIOA_BASE + 0x00u)
#define GPIOA_AFRH      REG(GPIOA_BASE + 0x24u)
#define PA8_AF_RTC_OUT  1u      /* RTC_OUT on PA8: check the datasheet AF table */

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
#define RTC_CR_ALRAIE   (1u << 12)
#define RTC_CR_POL      (1u << 20)
#define RTC_CR_OSEL_Msk (3u << 21)
#define RTC_CR_OSEL_ALRA (1u << 21)
#define RTC_ISR_ALRAWF  (1u << 0)
#define RTC_ISR_RSF     (1u << 5)
#define RTC_ISR_INIT    (1u << 7)
#define RTC_ISR_ALRAF   (1u << 8)
#define RTC_ALRMAR_MSK4 (1u << 31)              /* ignore date/weekday */

/* Cortex-M0+ SCB */
#define SCB_SCR         REG(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP (1u << 2)

#define DEEPSTOP_MAGIC  0x44535450u             /* "DSTP" */
#define DEEPSTOP_MAGIC_STR "0x44535450"

/* Retained SRAM, not cleared by startup. */
__attribute__((section(".noinit"), used)) volatile uint32_t deepstop_sp;
__attribute__((section(".noinit"), used)) volatile uint32_t deepstop_magic;

static uint32_t bcd2bin(uint32_t v) { return (v >> 4) * 10u + (v & 0xFu); }
static uint32_t bin2bcd(uint32_t v) { return ((v / 10u) << 4) | (v % 10u); }

static void rtc_unlock(void) { RTC_WPR = 0xCAu; RTC_WPR = 0x53u; }
static void rtc_lock(void)   { RTC_WPR = 0xFFu; }

/* rc_w0 flags: write 0 to clear, 1 elsewhere; keep INIT at 0. */
static void rtc_clear_alraf(void) { RTC_ISR = ~(RTC_ISR_ALRAF | RTC_ISR_INIT); }

static void clocks_on(void)
{
    RCC_AHBENR  |= RCC_AHBENR_GPIOAEN;
    RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
    (void)RCC_APB0ENR;
}

static uint32_t rtc_seconds_of_day(void)
{
    /* Shadow registers are stale after Deepstop/APB re-enable: resync. */
    RTC_ISR = ~(RTC_ISR_RSF | RTC_ISR_INIT);
    while (!(RTC_ISR & RTC_ISR_RSF)) { }
    uint32_t tr = RTC_TR;
    (void)RTC_DR;                               /* unlock shadow registers */
    return bcd2bin((tr >> 16) & 0x3Fu) * 3600u +
           bcd2bin((tr >> 8) & 0x7Fu) * 60u +
           bcd2bin(tr & 0x7Fu);
}

/*
 * Save callee-saved context to the stack and SP to retained RAM, then WFI.
 * Returns either directly (Deepstop not entered, e.g. pending event) or via
 * deepstop_resume_if_pending() after a Deepstop wakeup.
 */
__attribute__((naked, noinline)) static void deepstop_enter(void)
{
    __asm volatile(
        "push {r4-r7, lr}       \n"
        "mov  r0, r8            \n"
        "mov  r1, r9            \n"
        "mov  r2, r10           \n"
        "mov  r3, r11           \n"
        "push {r0-r3}           \n"
        "ldr  r0, =deepstop_sp  \n"
        "mov  r1, sp            \n"
        "str  r1, [r0]          \n"
        "dsb                    \n"
        "wfi                    \n"
        "isb                    \n"
        ".global deepstop_restore_regs \n"
        ".thumb_func            \n"
        "deepstop_restore_regs: \n"
        "pop  {r0-r3}           \n"
        "mov  r8, r0            \n"
        "mov  r9, r1            \n"
        "mov  r10, r2           \n"
        "mov  r11, r3           \n"
        "pop  {r4-r7, pc}       \n"
        ".ltorg                 \n");
}

/* Call first thing in Reset_Handler. Does not return if resuming. */
__attribute__((naked)) void deepstop_resume_if_pending(void)
{
    __asm volatile(
        "ldr  r0, =deepstop_magic \n"
        "ldr  r1, [r0]            \n"
        "ldr  r2, =" DEEPSTOP_MAGIC_STR " \n"
        "cmp  r1, r2              \n"
        "bne  1f                  \n"
        "movs r1, #0              \n"
        "str  r1, [r0]            \n"
        "ldr  r0, =deepstop_sp    \n"
        "ldr  r0, [r0]            \n"
        "msr  msp, r0             \n"
        "isb                      \n"
        "b    deepstop_restore_regs \n"
        "1: bx lr                 \n"
        ".ltorg                   \n");
}

static void sleep_chunk(uint32_t seconds)       /* 1 .. 86399 */
{
    uint32_t t = (rtc_seconds_of_day() + seconds) % 86400u;

    rtc_unlock();
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE | RTC_CR_OSEL_Msk);
    while (!(RTC_ISR & RTC_ISR_ALRAWF)) { }
    RTC_ALRMAR = RTC_ALRMAR_MSK4 |
                 (bin2bcd(t / 3600u) << 16) |
                 (bin2bcd((t / 60u) % 60u) << 8) |
                 bin2bcd(t % 60u);
    RTC_ALRMASSR = 0u;                          /* sub-seconds not compared */
    rtc_clear_alraf();
    /* Workaround for st-stm32wb0-09-rtc-alarm-no-deepstop-wakeup
       (ES0584 rev 3, section 2.5.1): output alarm A on PA8, active low. */
    RTC_CR |= RTC_CR_OSEL_ALRA | RTC_CR_POL | RTC_CR_ALRAE;
    rtc_lock();

    /* PA8 = RTC_OUT, pulled up so the active-low alarm gives a clean edge/level. */
    GPIOA_AFRH  = (GPIOA_AFRH & ~(0xFu << 0)) | (PA8_AF_RTC_OUT << 0);
    GPIOA_MODER = (GPIOA_MODER & ~(3u << 16)) | (2u << 16);
    PWR_PDCRA  &= ~PA8;
    PWR_PUCRA  |= PA8;

    /* Workaround for st-stm32wb0-09-rtc-alarm-no-deepstop-wakeup
       (ES0584 rev 3, section 2.5.1): PA8 low level is the Deepstop wakeup source. */
    PWR_CR7 |= PA8;
    PWR_SR3  = PA8;
    PWR_CR6 |= PA8;

    PWR_CR1 &= ~PWR_CR1_LPMS;                   /* Deepstop, not Shutdown */
    SCB_SCR |= SCB_SCR_SLEEPDEEP;

    /* Workaround for st-stm32wb0-09-rtc-interrupt-lost-run-mode
       (ES0584 rev 3, section 2.5.2): no RTC IRQ; poll ALRAF. Re-enter Deepstop
       on any other (spurious) wakeup until the alarm has really fired. */
    while (!(RTC_ISR & RTC_ISR_ALRAF)) {
        deepstop_magic = DEEPSTOP_MAGIC;
        deepstop_enter();
        deepstop_magic = 0u;
        clocks_on();                            /* core domain was reset */
    }

    SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
    PWR_CR6 &= ~PA8;
    PWR_SR3  = PA8;

    rtc_unlock();
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_OSEL_Msk | RTC_CR_POL);
    rtc_clear_alraf();
    rtc_lock();
}

void sleep_until_alarm(uint32_t seconds)
{
    clocks_on();
    while (seconds != 0u) {                     /* alarm A spans < 24 h */
        uint32_t chunk = seconds > 86399u ? 86399u : seconds;
        sleep_chunk(chunk);
        seconds -= chunk;
    }
}
