/*
 * STM32WB09KE (rev Z): sleep in Deepstop until RTC alarm A fires.
 *
 * Deepstop on STM32WB0x switches off the core (VDD12i) domain: the CPU and
 * most digital peripherals lose their state and the device restarts from the
 * reset vector on wakeup. RTC, PWR and RCC_CSR live in the always-on domain.
 * This file saves the CPU context on the stack (retained SRAM) and resumes
 * execution inside sleep_until_alarm() after the wakeup.
 *
 * Integration requirements:
 *  - Reset_Handler must call deepstop_resume_from_reset() as its very first
 *    action, before touching the stack or initialising .data/.bss.
 *  - The stack and .bss must be in retained SRAM (bank 0 is always retained,
 *    other banks need PWR_CR2.RAMRETx set by the application).
 *  - The RTC low-speed clock (LSE or LSI) must already be running.
 *  - Clock tree, GPIO and other core-domain peripherals are restored by the
 *    application in deepstop_wakeup_hook() (weak, overridable).
 *  - Precision is 1 s: the alarm fires at the next RTC second boundary that
 *    is `seconds` after the current calendar second.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* RTC (always-on domain) */
#define RTC_BASE        0x40004000u
#define RTC_TR          REG(RTC_BASE + 0x00u)
#define RTC_DR          REG(RTC_BASE + 0x04u)
#define RTC_CR          REG(RTC_BASE + 0x08u)
#define RTC_ISR         REG(RTC_BASE + 0x0Cu)
#define RTC_ALRMAR      REG(RTC_BASE + 0x1Cu)
#define RTC_WPR         REG(RTC_BASE + 0x24u)
#define RTC_ALRMASSR    REG(RTC_BASE + 0x44u)
#define RTC_CR_FMT      (1u << 6)
#define RTC_CR_ALRAE    (1u << 8)
#define RTC_CR_ALRAIE   (1u << 12)
#define RTC_ISR_ALRAWF  (1u << 0)
#define RTC_ISR_RSF     (1u << 5)
#define RTC_ISR_INIT    (1u << 7)
#define RTC_ISR_ALRAF   (1u << 8)
#define RTC_ALRM_MSK4   (1u << 31)          /* ignore date/weekday */
#define RTC_TR_PM       (1u << 22)
#define RTC_IRQN        11u

/* RCC */
#define RCC_BASE        0x48400000u
#define RCC_AHBENR      REG(RCC_BASE + 0x50u)
#define RCC_APB0ENR     REG(RCC_BASE + 0x54u)
#define RCC_APB1ENR     REG(RCC_BASE + 0x58u)
#define RCC_CSR         REG(RCC_BASE + 0x94u)
#define RCC_APB0ENR_RTCEN (1u << 12)
#define RCC_CSR_RMVF    (1u << 23)

/* PWR */
#define PWR_BASE        0x48500000u
#define PWR_CR1         REG(PWR_BASE + 0x00u)
#define PWR_CR3         REG(PWR_BASE + 0x08u)
#define PWR_SR1         REG(PWR_BASE + 0x10u)
#define PWR_CR1_LPMS    (1u << 0)           /* 0 = Deepstop, 1 = Shutdown */
#define PWR_CR3_EIWL0   (1u << 12)          /* RTC internal wakeup enable */
#define PWR_SR1_IWUF0   (1u << 12)          /* RTC internal wakeup flag   */

/* Cortex-M0+ core */
#define SYST_CSR        REG(0xE000E010u)
#define SYST_RVR        REG(0xE000E014u)
#define SYST_CVR        REG(0xE000E018u)
#define NVIC_ISER       REG(0xE000E100u)
#define NVIC_ICER       REG(0xE000E180u)
#define NVIC_ICPR       REG(0xE000E280u)
#define NVIC_IPR(n)     REG(0xE000E400u + 4u * (n))
#define SCB_ICSR        REG(0xE000ED04u)
#define SCB_VTOR        REG(0xE000ED08u)
#define SCB_SCR         REG(0xE000ED10u)
#define SCB_SHPR2       REG(0xE000ED1Cu)
#define SCB_SHPR3       REG(0xE000ED20u)
#define SCB_SCR_SLEEPDEEP (1u << 2)
#define SCB_ICSR_PENDSTCLR (1u << 25)

#define DAY_S           86400u
#define WAIT_LOOPS      200000u
#define DS_MAGIC        0x44535450u         /* "DSTP" */

typedef struct {
    uint32_t vtor, shpr2, shpr3, iser, ipr[8], syst_csr, syst_rvr;
    uint32_t ahbenr, apb0enr, apb1enr;
} core_ctx_t;

static core_ctx_t s_ctx;
static volatile uint32_t ds_magic __attribute__((used));
static volatile uint32_t ds_saved_sp __attribute__((used));

__attribute__((weak)) void deepstop_wakeup_hook(void) {}

/* ---- CPU context switch -------------------------------------------------- */

/* Saves r4-r11/lr on the stack, records SP, executes WFI.
 * Returns 0 if WFI returned normally (Deepstop not entered),
 * returns 1 when re-entered via deepstop_resume_from_reset(). */
__attribute__((naked, noinline)) static uint32_t cpu_save_and_wfi(void)
{
    __asm volatile(
        "push {r4-r7, lr}       \n"
        "mov  r4, r8            \n"
        "mov  r5, r9            \n"
        "mov  r6, r10           \n"
        "mov  r7, r11           \n"
        "push {r4-r7}           \n"
        "ldr  r0, =ds_saved_sp  \n"
        "mov  r1, sp            \n"
        "str  r1, [r0]          \n"
        "ldr  r0, =ds_magic     \n"
        "ldr  r1, =0x44535450   \n"
        "str  r1, [r0]          \n"
        "dsb                    \n"
        "wfi                    \n"
        "isb                    \n"
        "ldr  r0, =ds_magic     \n"
        "movs r1, #0            \n"
        "str  r1, [r0]          \n"
        "pop  {r4-r7}           \n"
        "mov  r8, r4            \n"
        "mov  r9, r5            \n"
        "mov  r10, r6           \n"
        "mov  r11, r7           \n"
        "movs r0, #0            \n"
        "pop  {r4-r7, pc}       \n"
        ".ltorg                 \n");
}

/* Call first thing in Reset_Handler. Returns normally on an ordinary reset;
 * on a Deepstop wakeup (no reset flag in RCC_CSR + saved context present)
 * it does not return here but resumes inside cpu_save_and_wfi(). */
__attribute__((naked)) void deepstop_resume_from_reset(void)
{
    __asm volatile(
        "ldr  r0, =ds_magic     \n"
        "ldr  r1, [r0]          \n"
        "ldr  r2, =0x44535450   \n"
        "cmp  r1, r2            \n"
        "bne  1f                \n"
        "ldr  r1, =0x48400094   \n"   /* RCC_CSR: 0 => wakeup, not reset */
        "ldr  r1, [r1]          \n"
        "cmp  r1, #0            \n"
        "bne  1f                \n"
        "cpsid i                \n"
        "movs r1, #0            \n"
        "str  r1, [r0]          \n"
        "ldr  r0, =ds_saved_sp  \n"
        "ldr  r0, [r0]          \n"
        "msr  msp, r0           \n"
        "isb                    \n"
        "pop  {r4-r7}           \n"
        "mov  r8, r4            \n"
        "mov  r9, r5            \n"
        "mov  r10, r6           \n"
        "mov  r11, r7           \n"
        "movs r0, #1            \n"
        "pop  {r4-r7, pc}       \n"
        "1:                     \n"
        "bx   lr                \n"
        ".ltorg                 \n");
}

static void core_save(core_ctx_t *c)
{
    c->vtor = SCB_VTOR; c->shpr2 = SCB_SHPR2; c->shpr3 = SCB_SHPR3;
    c->iser = NVIC_ISER;
    for (uint32_t i = 0; i < 8u; i++) c->ipr[i] = NVIC_IPR(i);
    c->syst_csr = SYST_CSR; c->syst_rvr = SYST_RVR;
    c->ahbenr = RCC_AHBENR; c->apb0enr = RCC_APB0ENR; c->apb1enr = RCC_APB1ENR;
}

static void core_restore(const core_ctx_t *c)
{
    RCC_AHBENR = c->ahbenr; RCC_APB0ENR = c->apb0enr; RCC_APB1ENR = c->apb1enr;
    (void)RCC_APB1ENR;
    SCB_VTOR = c->vtor; SCB_SHPR2 = c->shpr2; SCB_SHPR3 = c->shpr3;
    for (uint32_t i = 0; i < 8u; i++) NVIC_IPR(i) = c->ipr[i];
    NVIC_ISER = c->iser;
    SYST_RVR = c->syst_rvr; SYST_CVR = 0u;      /* left stopped; see caller */
}

/* ---- RTC helpers ---------------------------------------------------------- */

static inline void rtc_unlock(void) { RTC_WPR = 0xCAu; RTC_WPR = 0x53u; }
static inline void rtc_lock(void)   { RTC_WPR = 0xFFu; }

static bool wait_set(uint32_t mask)
{
    for (uint32_t n = WAIT_LOOPS; n; n--)
        if (RTC_ISR & mask) return true;
    return false;
}

static uint32_t bcd2(uint32_t v) { return (v >> 4) * 10u + (v & 0xFu); }
static uint32_t tobcd(uint32_t v) { return ((v / 10u) << 4) | (v % 10u); }

/* Current time of day in seconds, or UINT32_MAX if the RTC is not ticking. */
static uint32_t rtc_now(void)
{
    rtc_unlock();
    RTC_ISR = ~(RTC_ISR_RSF | RTC_ISR_INIT) & 0x0001FFFFu;   /* resync shadows */
    bool ok = wait_set(RTC_ISR_RSF);
    rtc_lock();
    if (!ok) return UINT32_MAX;

    uint32_t tr = RTC_TR;
    (void)RTC_DR;                                    /* unlock shadow regs */
    uint32_t h = bcd2((tr >> 16) & 0x3Fu);
    if (RTC_CR & RTC_CR_FMT) h = (h % 12u) + ((tr & RTC_TR_PM) ? 12u : 0u);
    return h * 3600u + bcd2((tr >> 8) & 0x7Fu) * 60u + bcd2(tr & 0x7Fu);
}

static bool rtc_arm_alarm_a(uint32_t tod)
{
    uint32_t h = tod / 3600u, m = (tod / 60u) % 60u, s = tod % 60u;
    uint32_t pm = 0u;
    if (RTC_CR & RTC_CR_FMT) {
        pm = (h >= 12u) ? RTC_TR_PM : 0u;
        h %= 12u;
        if (h == 0u) h = 12u;
    }

    rtc_unlock();
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE);
    bool ok = wait_set(RTC_ISR_ALRAWF);
    if (ok) {
        RTC_ALRMAR = RTC_ALRM_MSK4 | pm | (tobcd(h) << 16) | (tobcd(m) << 8) | tobcd(s);
        RTC_ALRMASSR = 0u;                           /* no sub-second match */
        RTC_ISR = ~(RTC_ISR_ALRAF | RTC_ISR_INIT) & 0x0001FFFFu;
        RTC_CR |= RTC_CR_ALRAE | RTC_CR_ALRAIE;
    }
    rtc_lock();
    return ok;
}

static void rtc_disarm_alarm_a(void)
{
    rtc_unlock();
    RTC_CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE);
    RTC_ISR = ~(RTC_ISR_ALRAF | RTC_ISR_INIT) & 0x0001FFFFu;
    rtc_lock();
}

/* ---- Deepstop ------------------------------------------------------------- */

static void sleep_chunk(uint32_t secs)          /* 1 .. DAY_S-1 */
{
    uint32_t primask;
    __asm volatile("mrs %0, primask\n cpsid i" : "=r"(primask) :: "memory");

    RCC_APB0ENR |= RCC_APB0ENR_RTCEN;
    (void)RCC_APB0ENR;

    uint32_t start = rtc_now();
    if (start == UINT32_MAX || !rtc_arm_alarm_a((start + secs) % DAY_S))
        goto out;

    uint32_t rtc_irq_was_on = NVIC_ISER & (1u << RTC_IRQN);
    uint32_t cr3 = PWR_CR3;

    PWR_CR1 &= ~PWR_CR1_LPMS;                    /* Deepstop, not Shutdown */
    PWR_SR1 = PWR_SR1_IWUF0;                     /* clear stale RTC wake   */
    PWR_CR3 = cr3 | PWR_CR3_EIWL0;
    RCC_CSR |= RCC_CSR_RMVF;                     /* CSR==0 marks a wakeup  */

    /* RTC IRQ enabled (masked by PRIMASK) so WFI also wakes if the device
     * falls back to plain sleep. SysTick stopped so it cannot keep us awake. */
    NVIC_ISER = 1u << RTC_IRQN;
    core_save(&s_ctx);
    SYST_CSR = s_ctx.syst_csr & ~1u;
    SCB_ICSR = SCB_ICSR_PENDSTCLR;

    while (!(RTC_ISR & RTC_ISR_ALRAF)) {
        uint32_t now = rtc_now();
        if (now == UINT32_MAX || (now + DAY_S - start) % DAY_S >= secs)
            break;                               /* match missed / RTC dead */
        SCB_SCR |= SCB_SCR_SLEEPDEEP;
        if (cpu_save_and_wfi()) {                /* came back through reset */
            core_restore(&s_ctx);
            deepstop_wakeup_hook();
        }
        SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
    }

    rtc_disarm_alarm_a();
    PWR_SR1 = PWR_SR1_IWUF0;
    PWR_CR3 = cr3;
    if (!rtc_irq_was_on) NVIC_ICER = 1u << RTC_IRQN;
    NVIC_ICPR = 1u << RTC_IRQN;
    SYST_CVR = 0u;
    SYST_CSR = s_ctx.syst_csr;
out:
    __asm volatile("msr primask, %0" :: "r"(primask) : "memory");
}

void sleep_until_alarm(uint32_t seconds)
{
    while (seconds) {
        uint32_t chunk = (seconds < DAY_S) ? seconds : (DAY_S - 1u);
        sleep_chunk(chunk);
        seconds -= chunk;
    }
}
