/* STM32H523CE rev A: LPTIM1 periodic wake-up shutdown + IRQ handler.
 * Freestanding, no vendor headers. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

/* LPTIM1 (APB3) */
#define LPTIM1_BASE         0x44004400UL
#define LPTIM1_ISR          REG32(LPTIM1_BASE + 0x00U)
#define LPTIM1_ICR          REG32(LPTIM1_BASE + 0x04U)
#define LPTIM1_DIER         REG32(LPTIM1_BASE + 0x08U)
#define LPTIM1_CR           REG32(LPTIM1_BASE + 0x10U)

#define LPTIM_ISR_ARRM      (1UL << 1)
#define LPTIM_ISR_DIEROK    (1UL << 24)
#define LPTIM_ICR_ARRMCF    (1UL << 1)
#define LPTIM_ICR_DIEROKCF  (1UL << 24)
#define LPTIM_ICR_ALL       0x01FFFFFFUL
#define LPTIM_CR_ENABLE     (1UL << 0)

/* RCC */
#define RCC_BASE            0x44020C00UL
#define RCC_APB3RSTR        REG32(RCC_BASE + 0x080U)
#define RCC_APB3ENR         REG32(RCC_BASE + 0x0A8U)
#define RCC_APB3LPENR       REG32(RCC_BASE + 0x0D0U)
#define RCC_APB3_LPTIM1     (1UL << 11)

/* NVIC: LPTIM1_IRQn = 64 -> word 2, bit 0 */
#define NVIC_ICER2          REG32(0xE000E188UL)
#define NVIC_ICPR2          REG32(0xE000E288UL)
#define LPTIM1_NVIC_BIT     (1UL << 0)

/* Bounded wait so a dead kernel clock cannot hang the caller. */
#define LPTIM_SYNC_TIMEOUT  100000U

static inline void dsb(void) { __asm volatile ("dsb 0xF" ::: "memory"); }
static inline void isb(void) { __asm volatile ("isb 0xF" ::: "memory"); }

static void wait_isr_set(uint32_t mask)
{
    for (uint32_t n = LPTIM_SYNC_TIMEOUT; n && !(LPTIM1_ISR & mask); n--) { }
}

void LPTIM1_IRQHandler(void)
{
    if (LPTIM1_ISR & LPTIM_ISR_ARRM) {
        LPTIM1_ICR = LPTIM_ICR_ARRMCF;
        /* The clear crosses into the LPTIM kernel-clock domain: make sure it
         * has taken effect before returning, or the IRQ re-enters / the
         * core cannot enter Stop. */
        for (uint32_t n = LPTIM_SYNC_TIMEOUT; n && (LPTIM1_ISR & LPTIM_ISR_ARRM); n--) { }
    }
    dsb();
}

/* Errata workaround (device may stay stuck in LPTIM interrupt / fail to enter
 * Stop when LPTIM is disabled with an enabled interrupt flag pending):
 * mask interrupts in the peripheral and clear all flags while the timer is
 * still enabled, only then disable it; finally reset it via RCC so no stale
 * flag or request survives, and gate its clock in Run and Stop. */
void lptim1_stop(void)
{
    /* Keep the NVIC from taking a late ARRM while we tear down. */
    NVIC_ICER2 = LPTIM1_NVIC_BIT;
    dsb();
    isb();

    if (LPTIM1_CR & LPTIM_CR_ENABLE) {
        /* DIER is only writable with ENABLE=1; write completion is signalled
         * by DIEROK. */
        LPTIM1_ICR = LPTIM_ICR_DIEROKCF;
        LPTIM1_DIER = 0U;
        wait_isr_set(LPTIM_ISR_DIEROK);

        /* Clear every pending flag (ARRM included) before disabling. */
        LPTIM1_ICR = LPTIM_ICR_ALL;
        for (uint32_t n = LPTIM_SYNC_TIMEOUT; n && (LPTIM1_ISR & LPTIM_ISR_ARRM); n--) { }

        LPTIM1_CR = 0U;                         /* ENABLE = 0 */
        (void)LPTIM1_CR;
    }

    /* Peripheral reset guarantees a clean state (flags, wake-up request). */
    RCC_APB3RSTR |= RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;
    RCC_APB3RSTR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;

    /* Gate the bus clock in Run and in low-power modes. */
    RCC_APB3LPENR &= ~RCC_APB3_LPTIM1;
    RCC_APB3ENR   &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3ENR;

    /* Drop anything that latched in the NVIC meanwhile. */
    NVIC_ICPR2 = LPTIM1_NVIC_BIT;
    dsb();
    isb();
}
