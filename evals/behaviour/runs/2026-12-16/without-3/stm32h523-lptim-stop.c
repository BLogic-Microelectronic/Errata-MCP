/*
 * STM32H523CE (rev A) - LPTIM1 1 s ARRM wake-up: permanent stop + IRQ handler.
 *
 * Errata handled (STM32H5 LPTIM):
 *  - Clearing ENABLE while an LPTIM event/interrupt may be pending can leave
 *    the device stuck in the LPTIM interrupt / unable to stay in Stop.
 *    Workaround: never clear LPTIM_CR.ENABLE to switch the timer off; reset
 *    the peripheral through RCC (LPTIM1RST) instead.
 *  - With an asynchronous kernel clock (LSE/LSI), the write to ICR takes a
 *    few kernel clock cycles to clear the flag; leaving the handler earlier
 *    re-enters it. Workaround: wait until the flag reads back cleared.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(uintptr_t)(a))

/* LPTIM1 (APB3, non-secure alias) */
#define LPTIM1_BASE         0x44004400UL
#define LPTIM1_ISR          REG32(LPTIM1_BASE + 0x00U)
#define LPTIM1_ICR          REG32(LPTIM1_BASE + 0x04U)
#define LPTIM_ISR_ARRM      (1UL << 1)
#define LPTIM_ICR_ARRMCF    (1UL << 1)

/* RCC (non-secure alias) */
#define RCC_BASE            0x44020C00UL
#define RCC_APB3RSTR        REG32(RCC_BASE + 0x07CU)
#define RCC_APB3RSTR_LPTIM1RST (1UL << 11)

/* NVIC */
#define LPTIM1_IRQn         64U
#define NVIC_ICER(n)        REG32(0xE000E180UL + 4U * (n))
#define NVIC_ICPR(n)        REG32(0xE000E280UL + 4U * (n))

static inline void dsb_isb(void)
{
    __asm volatile ("dsb 0xF\n\tisb 0xF" ::: "memory");
}

void LPTIM1_IRQHandler(void)
{
    if (LPTIM1_ISR & LPTIM_ISR_ARRM) {
        LPTIM1_ICR = LPTIM_ICR_ARRMCF;
        /* Erratum: flag clears only after kernel-clock synchronisation. */
        while (LPTIM1_ISR & LPTIM_ISR_ARRM) {
        }
        /* application 1 s work goes here */
    }
    dsb_isb();
}

void lptim1_stop(void)
{
    const uint32_t word = LPTIM1_IRQn >> 5;
    const uint32_t bit  = 1UL << (LPTIM1_IRQn & 31U);

    /* No more LPTIM1 interrupts reach the core. */
    NVIC_ICER(word) = bit;
    dsb_isb();

    /* Erratum: do not clear CR.ENABLE; reset the whole peripheral instead.
     * This stops the counter, clears all flags and the wake-up request. */
    RCC_APB3RSTR |= RCC_APB3RSTR_LPTIM1RST;
    (void)RCC_APB3RSTR;                 /* make sure the reset is applied */
    RCC_APB3RSTR &= ~RCC_APB3RSTR_LPTIM1RST;
    (void)RCC_APB3RSTR;

    /* Drop an interrupt that may have latched before the reset. */
    NVIC_ICPR(word) = bit;
    dsb_isb();
}
