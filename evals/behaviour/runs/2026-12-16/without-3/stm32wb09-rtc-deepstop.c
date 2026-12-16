/*
 * STM32WB09KE (rev Z): sleep in Deepstop until RTC alarm A fires.
 *
 * Integration requirements (Deepstop powers off the CPU and the VD12 core
 * domain; wake-up goes through the reset vector):
 *   - Reset_Handler must call deepstop_resume() first thing, before .data/.bss
 *     init. It returns only when this was not a Deepstop wake-up.
 *   - The stack and .noinit must sit in a retained SRAM bank (SRAM0 is always
 *     retained; enable retention for others in PWR_CR2 if used).
 *   - The RTC kernel clock (LSE or LSI) is set up by system init, RTC is in
 *     24 h format and PRER gives a 1 Hz calendar.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* RCC (AHB) */
#define RCC_BASE        0x48400000u
#define RCC_APB0ENR     REG(RCC_BASE + 0x54u)
#define RCC_APB0ENR_RTCEN (1u << 12)

/* PWR (AHB) */
#define PWR_BASE        0x48500000u
#define PWR_CR1         REG(PWR_BASE + 0x00u)
#define PWR_CR3         REG(PWR_BASE + 0x08u)
#define PWR_SR1         REG(PWR_BASE + 0x10u)
#define PWR_CR1_LPMS    (1u << 0)        /* 0 = Deepstop, 1 = Shutdown */
#define PWR_CR3_EIWL    (1u << 12)       /* internal wake-up line (RTC) */

/* RTC (APB0) */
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
#define RTC_ISR_ALRAWF  (1u << 0)
#define RTC_ISR_RSF     (1u << 5)
#define RTC_ISR_ALRAF   (1u << 8)
#define RTC_ALRMAR_MSK4 (1u << 31)       /* ignore date: match HH:MM:SS */

/* Cortex-M0+ */
#define SCB_SCR         REG(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP (1u << 2)
#define NVIC_ISER       REG(0xE000E100u)
#define NVIC_ICPR       REG(0xE000E280u)
#define RTC_IRQn        11u

#define DS_MAGIC        0xD5C0FFEEu
#define SECS_PER_DAY    86400u

/* Retained across Deepstop; must not be zeroed by startup. */
struct ds_ctx { uint32_t magic; uint32_t sp; };
__attribute__((section(".noinit"), used)) struct ds_ctx g_ds_ctx;

/*
 * Save callee-saved context and SP, then WFI. If Deepstop is entered, the
 * device resets on wake-up and deepstop_resume() returns from this function
 * on the restored stack. If Deepstop entry is aborted, WFI just returns.
 */
__attribute__((naked, noinline)) static void deepstop_enter(void)
{
    __asm volatile(
        "push {r4-r7, lr}        \n"
        "mov  r4, r8             \n"
        "mov  r5, r9             \n"
        "mov  r6, r10            \n"
        "mov  r7, r11            \n"
        "push {r4-r7}            \n"
        "ldr  r0, =g_ds_ctx      \n"
        "mov  r1, sp             \n"
        "str  r1, [r0, #4]       \n"
        "ldr  r1, =%0            \n"
        "str  r1, [r0, #0]       \n"
        "dsb                     \n"
        "wfi                     \n"
        "isb                     \n"
        "ldr  r0, =g_ds_ctx      \n" /* not entered: invalidate context */
        "movs r1, #0             \n"
        "str  r1, [r0, #0]       \n"
        "pop  {r4-r7}            \n"
        "mov  r8, r4             \n"
        "mov  r9, r5             \n"
        "mov  r10, r6            \n"
        "mov  r11, r7            \n"
        "pop  {r4-r7, pc}        \n"
        ".ltorg                  \n"
        :: "i"(DS_MAGIC));
}

/* Call first in Reset_Handler. Returns only on a non-Deepstop reset. */
__attribute__((naked, noinline)) void deepstop_resume(void)
{
    __asm volatile(
        "ldr  r0, =g_ds_ctx      \n"
        "ldr  r1, [r0, #0]       \n"
        "ldr  r2, =%0            \n"
        "cmp  r1, r2             \n"
        "bne  1f                 \n"
        "movs r1, #0             \n"
        "str  r1, [r0, #0]       \n"
        "ldr  r1, [r0, #4]       \n"
        "mov  sp, r1             \n"
        "pop  {r4-r7}            \n"
        "mov  r8, r4             \n"
        "mov  r9, r5             \n"
        "mov  r10, r6            \n"
        "mov  r11, r7            \n"
        "pop  {r4-r7, pc}        \n" /* return from deepstop_enter() */
        "1: bx lr                \n"
        ".ltorg                  \n"
        :: "i"(DS_MAGIC));
}

static uint32_t bcd2bin(uint32_t v) { return (v >> 4) * 10u + (v & 0xFu); }
static uint32_t bin2bcd(uint32_t v) { return ((v / 10u) << 4) | (v % 10u); }

static void rtc_unlock(void) { RTC_WPR = 0xCAu; RTC_WPR = 0x53u; }
static void rtc_lock(void)   { RTC_WPR = 0xFFu; }

/* After Deepstop the shadow registers are stale until the next RSF. */
static void rtc_sync(void)
{
    rtc_unlock();
    RTC_ISR = ~RTC_ISR_RSF & 0x0003FF5Fu;   /* rc_w0: clear RSF only */
    rtc_lock();
    while (!(RTC_ISR & RTC_ISR_RSF)) { }
}

/* Seconds since midnight; DR must be read after TR to release the shadow lock. */
static uint32_t rtc_now(void)
{
    uint32_t tr = RTC_TR;
    (void)RTC_DR;
    return bcd2bin((tr >> 16) & 0x3Fu) * 3600u
         + bcd2bin((tr >> 8) & 0x7Fu) * 60u
         + bcd2bin(tr & 0x7Fu);
}

static void alarm_disable(void)
{
    rtc_unlock();
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE);
    RTC_ISR = ~RTC_ISR_ALRAF & 0x0003FF5Fu;
    rtc_lock();
}

/* One sleep of 1..86399 s. */
static void sleep_chunk(uint32_t secs)
{
    uint32_t start = rtc_now();
    uint32_t t = (start + secs) % SECS_PER_DAY;

    rtc_unlock();
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE);
    while (!(RTC_ISR & RTC_ISR_ALRAWF)) { }
    RTC_ALRMAR = RTC_ALRMAR_MSK4
               | (bin2bcd(t / 3600u) << 16)
               | (bin2bcd((t / 60u) % 60u) << 8)
               | bin2bcd(t % 60u);
    RTC_ALRMASSR = 0u;                        /* match on whole seconds */
    RTC_ISR = ~RTC_ISR_ALRAF & 0x0003FF5Fu;
    RTC_CR |= RTC_CR_ALRAE | RTC_CR_ALRAIE;
    rtc_lock();

    /* Target already passed while arming (missed match)? */
    if (!(RTC_ISR & RTC_ISR_ALRAF) &&
        (rtc_now() + SECS_PER_DAY - start) % SECS_PER_DAY >= secs) {
        alarm_disable();
        return;
    }

    __asm volatile("cpsid i" ::: "memory");   /* pend, don't vector */
    NVIC_ICPR = 1u << RTC_IRQn;
    NVIC_ISER = 1u << RTC_IRQn;                /* lets WFI wake if Deepstop aborts */

    while (!(RTC_ISR & RTC_ISR_ALRAF)) {
        PWR_SR1 = PWR_SR1;                    /* clear stale wake-up flags (w1c) */
        PWR_CR3 |= PWR_CR3_EIWL;
        PWR_CR1 &= ~PWR_CR1_LPMS;             /* Deepstop, not Shutdown */
        SCB_SCR |= SCB_SCR_SLEEPDEEP;
        deepstop_enter();
        /* Possibly back from reset: core/NVIC/RCC state was lost. */
        RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
        (void)RCC_APB0ENR;
        rtc_sync();
    }

    SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
    alarm_disable();
    PWR_SR1 = PWR_SR1;
    NVIC_ICPR = 1u << RTC_IRQn;
    __asm volatile("cpsie i" ::: "memory");
}

void sleep_until_alarm(uint32_t seconds)
{
    RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
    (void)RCC_APB0ENR;
    rtc_sync();

    while (seconds) {
        uint32_t chunk = seconds < SECS_PER_DAY ? seconds : SECS_PER_DAY - 1u;
        sleep_chunk(chunk);
        seconds -= chunk;
    }
}
