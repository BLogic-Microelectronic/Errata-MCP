/* STM32H523CE rev A - LPTIM1 periodic wake-up: stop + IRQ handler. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)        (*(volatile uint32_t *)(a))

/* LPTIM1 (APB3, non-secure alias) */
#define LPTIM1_BASE     0x44004400UL
#define LPTIM1_ICR      REG32(LPTIM1_BASE + 0x04UL)
#define LPTIM_ICR_ARRMCF (1UL << 1)

/* RCC (non-secure alias) */
#define RCC_BASE        0x44020C00UL
#define RCC_APB3RSTR    REG32(RCC_BASE + 0x080UL)
#define RCC_APB3ENR     REG32(RCC_BASE + 0x0A8UL)
#define RCC_APB3_LPTIM1 (1UL << 11)   /* LPTIM1RST / LPTIM1EN */

/* NVIC: LPTIM1_IRQn = 64 -> word 2, bit 0 */
#define LPTIM1_IRQN     64U
#define NVIC_ICER(n)    REG32(0xE000E180UL + 4UL * (n))
#define NVIC_ICPR(n)    REG32(0xE000E280UL + 4UL * (n))
#define LPTIM1_IRQ_WORD (LPTIM1_IRQN / 32U)
#define LPTIM1_IRQ_BIT  (1UL << (LPTIM1_IRQN % 32U))

static inline void barrier(void)
{
    __asm volatile ("dsb 0xF\n\tisb 0xF" ::: "memory");
}

void lptim1_stop(void)
{
    /* Mask LPTIM1 in the NVIC first so nothing races with the reset. */
    NVIC_ICER(LPTIM1_IRQ_WORD) = LPTIM1_IRQ_BIT;
    barrier();

    /* Workaround for st-stm32h5-523-lptim-stuck-interrupt-on-disable
     * (ES0621 rev 3, section 2.10.1): do not clear LPTIM_CR.ENABLE, which can
     * freeze the wakeup interrupt active and block Stop entry. Instead reset
     * the whole LPTIM1 through RCC; this also clears ISR/DIER/CR. */
    RCC_APB3RSTR |= RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;                 /* ensure the write has landed */
    RCC_APB3RSTR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;

    /* Gate the bus clock: no further use of LPTIM1. */
    RCC_APB3ENR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3ENR;

    /* Drop any interrupt latched before the reset. */
    NVIC_ICPR(LPTIM1_IRQ_WORD) = LPTIM1_IRQ_BIT;
    barrier();
}

void LPTIM1_IRQHandler(void)
{
    /* Clear ARRM via ICR only (DIER is left untouched; see
     * st-stm32h5-523-lptim-dier-write-clears-flag, ES0621 2.10.3). */
    LPTIM1_ICR = LPTIM_ICR_ARRMCF;
    barrier();   /* flag clear must complete before exception return */
}
