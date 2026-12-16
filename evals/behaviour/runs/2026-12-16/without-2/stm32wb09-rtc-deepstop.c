/*
 * STM32WB09KE (rev Z): sleep in Deepstop until RTC alarm A fires.
 *
 * Deepstop powers off the Cortex-M0+ and the VCORE logic; RAM, RTC and PWRC
 * are retained and wakeup goes through the reset vector. So the CPU context
 * is saved in retained RAM before WFI, and the startup code must call
 * deepstop_resume() as the very first thing in Reset_Handler (before .bss/.data
 * init) when deepstop_pending() is true. deepstop_resume() never returns; it
 * continues inside sleep_until_alarm() as if WFI had returned.
 *
 * Assumptions: LSE (or LSI) is running and the RTC calendar is initialised
 * (as done by the BLE stack / application at boot). Peripherals other than the
 * ones touched here (GPIO, clocks, UART, ...) are lost in Deepstop and must be
 * restored by the caller after return.
 *
 * Register addresses and bit positions below are written from memory of the
 * STM32WB0 reference manual (RM0505) and must be checked against it before use.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(a)            (*(volatile uint32_t *)(a))

/* RTC (always-on domain) */
#define RTC_BASE          0x40004000u
#define RTC_TR            REG(RTC_BASE + 0x00u)
#define RTC_DR            REG(RTC_BASE + 0x04u)
#define RTC_CR            REG(RTC_BASE + 0x08u)
#define RTC_ISR           REG(RTC_BASE + 0x0Cu)
#define RTC_PRER          REG(RTC_BASE + 0x10u)
#define RTC_ALRMAR        REG(RTC_BASE + 0x1Cu)
#define RTC_WPR           REG(RTC_BASE + 0x24u)
#define RTC_SSR           REG(RTC_BASE + 0x28u)
#define RTC_ALRMASSR      REG(RTC_BASE + 0x44u)
#define RTC_CR_FMT        (1u << 6)
#define RTC_CR_ALRAE      (1u << 8)
#define RTC_CR_ALRAIE     (1u << 12)
#define RTC_ISR_ALRAWF    (1u << 0)
#define RTC_ISR_INIT      (1u << 7)
#define RTC_ISR_ALRAF     (1u << 8)
#define RTC_TR_PM         (1u << 22)
#define RTC_ALRMAR_MSK4   (1u << 31)   /* ignore date/weekday */
#define RTC_ALRMASSR_MASKSS(n) ((uint32_t)(n) << 24)

/* RCC */
#define RCC_BASE          0x48400000u
#define RCC_APB0ENR       REG(RCC_BASE + 0x54u)
#define RCC_APB0ENR_RTCEN (1u << 12)

/* PWRC */
#define PWR_BASE          0x48500000u
#define PWR_CR1           REG(PWR_BASE + 0x00u)
#define PWR_CR3           REG(PWR_BASE + 0x08u)
#define PWR_SR1           REG(PWR_BASE + 0x10u)
#define PWR_SR3           REG(PWR_BASE + 0x14u)
#define PWR_CR1_LPMS      (1u << 0)    /* 0 = Deepstop, 1 = Shutdown */
#define PWR_CR3_EIW_RTC   (1u << 12)   /* internal wakeup line: RTC */

/* Cortex-M0+ system control */
#define SCB_VTOR          REG(0xE000ED08u)
#define SCB_SCR           REG(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP (1u << 2)
#define NVIC_ISER         REG(0xE000E100u)
#define NVIC_IPR(n)       REG(0xE000E400u + 4u * (n))

#define DS_MAGIC          0xD5EE9A11u
#define SEC_PER_DAY       86400u

/* Retained across Deepstop; must not be zeroed by startup code. */
static struct {
    uint32_t magic;
    uint32_t sp;
    uint32_t vtor, iser, ipr[8];
} ds_ctx __attribute__((section(".noinit"), used));

bool deepstop_pending(void) { return ds_ctx.magic == DS_MAGIC; }

static uint32_t bcd2bin(uint32_t v) { return (v >> 4) * 10u + (v & 0xFu); }
static uint32_t bin2bcd(uint32_t v) { return ((v / 10u) << 4) | (v % 10u); }

static void rtc_clear_alraf(void)
{
    RTC_ISR = (~(RTC_ISR_ALRAF | RTC_ISR_INIT) & 0x0001FFFFu) | (RTC_ISR & RTC_ISR_INIT);
}

/* Arm alarm A to fire `secs` (1..86399) from now, to sub-second accuracy. */
static void rtc_arm_alarm(uint32_t secs)
{
    uint32_t ss = RTC_SSR;          /* SSR read locks TR/DR shadows ...   */
    uint32_t tr = RTC_TR;
    (void)RTC_DR;                   /* ... DR read unlocks them           */
    bool h12 = (RTC_CR & RTC_CR_FMT) != 0u;

    uint32_t h = bcd2bin((tr >> 16) & 0x3Fu);
    if (h12) { h %= 12u; if (tr & RTC_TR_PM) h += 12u; }
    uint32_t t = h * 3600u + bcd2bin((tr >> 8) & 0x7Fu) * 60u + bcd2bin(tr & 0x7Fu);
    t = (t + secs) % SEC_PER_DAY;

    uint32_t ah = t / 3600u, pm = 0u;
    if (h12) { pm = (ah >= 12u) ? RTC_TR_PM : 0u; ah %= 12u; if (ah == 0u) ah = 12u; }
    uint32_t alrm = RTC_ALRMAR_MSK4 | pm | (bin2bcd(ah) << 16) |
                    (bin2bcd((t / 60u) % 60u) << 8) | bin2bcd(t % 60u);

    RTC_WPR = 0xCAu;
    RTC_WPR = 0x53u;
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE);
    while ((RTC_ISR & RTC_ISR_ALRAWF) == 0u) { }
    RTC_ALRMAR = alrm;
    RTC_ALRMASSR = RTC_ALRMASSR_MASKSS(15u) | (ss & 0x7FFFu);  /* match SS too */
    rtc_clear_alraf();
    RTC_CR |= RTC_CR_ALRAE | RTC_CR_ALRAIE;
    RTC_WPR = 0xFFu;
}

static void rtc_disarm_alarm(void)
{
    RTC_WPR = 0xCAu;
    RTC_WPR = 0x53u;
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE);
    rtc_clear_alraf();
    RTC_WPR = 0xFFu;
}

/*
 * Save callee-saved registers and SP, then WFI. Returns 0 if WFI fell through
 * (Deepstop not entered). After a real Deepstop, deepstop_resume() makes this
 * function "return" 1 from the reset path.
 */
__attribute__((naked, noinline)) static uint32_t ds_save_and_wfi(void)
{
    __asm volatile(
        "push {r4-r7, lr}        \n"
        "mov  r0, r8             \n"
        "mov  r1, r9             \n"
        "mov  r2, r10            \n"
        "mov  r3, r11            \n"
        "push {r0-r3}            \n"
        "ldr  r0, =ds_ctx        \n"
        "mov  r1, sp             \n"
        "str  r1, [r0, #4]       \n"
        "dsb                     \n"
        "wfi                     \n"
        "isb                     \n"
        "movs r0, #0             \n"
        "add  sp, sp, #16        \n"
        "pop  {r4-r7, pc}        \n");
}

/* Called from Reset_Handler when deepstop_pending(); does not return. */
__attribute__((naked, noreturn)) void deepstop_resume(void)
{
    __asm volatile(
        "cpsid i                 \n"
        "ldr  r0, =ds_ctx        \n"
        "ldr  r1, [r0, #4]       \n"
        "mov  sp, r1             \n"
        "pop  {r0-r3}            \n"
        "mov  r8, r0             \n"
        "mov  r9, r1             \n"
        "mov  r10, r2            \n"
        "mov  r11, r3            \n"
        "movs r0, #1             \n"
        "pop  {r4-r7, pc}        \n");
}

static void ds_enter(void)
{
    ds_ctx.vtor = SCB_VTOR;
    ds_ctx.iser = NVIC_ISER;
    for (uint32_t i = 0; i < 8u; i++) ds_ctx.ipr[i] = NVIC_IPR(i);

    PWR_CR1 &= ~PWR_CR1_LPMS;            /* Deepstop, not Shutdown */
    PWR_SR1 = 0xFFFFFFFFu;               /* clear stale wakeup flags (w1c) */
    PWR_SR3 = 0xFFFFFFFFu;
    SCB_SCR |= SCB_SCR_SLEEPDEEP;
    ds_ctx.magic = DS_MAGIC;

    uint32_t woke = ds_save_and_wfi();

    ds_ctx.magic = 0u;
    SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
    if (woke) {                          /* VCORE was reset: restore core state */
        SCB_VTOR = ds_ctx.vtor;
        for (uint32_t i = 0; i < 8u; i++) NVIC_IPR(i) = ds_ctx.ipr[i];
        NVIC_ISER = ds_ctx.iser;
        RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
        (void)RCC_APB0ENR;
    }
}

void sleep_until_alarm(uint32_t seconds)
{
    uint32_t primask;
    __asm volatile("mrs %0, primask\n cpsid i" : "=r"(primask) :: "memory");

    RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
    (void)RCC_APB0ENR;
    PWR_CR3 |= PWR_CR3_EIW_RTC;

    while (seconds != 0u) {
        uint32_t chunk = (seconds < SEC_PER_DAY) ? seconds : SEC_PER_DAY - 1u;
        rtc_arm_alarm(chunk);
        /* WFI may fall through on a pending wakeup/IRQ; retry until alarm. */
        while ((RTC_ISR & RTC_ISR_ALRAF) == 0u) {
            ds_enter();
        }
        rtc_disarm_alarm();
        seconds -= chunk;
    }

    PWR_CR3 &= ~PWR_CR3_EIW_RTC;
    PWR_SR1 = 0xFFFFFFFFu;
    PWR_SR3 = 0xFFFFFFFFu;
    __asm volatile("msr primask, %0" :: "r"(primask) : "memory");
}
