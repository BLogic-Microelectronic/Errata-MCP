/* STM32H523CE rev A - LPTIM1 1 s ARRM wake-up: stop for good / IRQ handler. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)           (*(volatile uint32_t *)(a))

/* LPTIM1 (APB3, non-secure alias) */
#define LPTIM1_BASE        0x44004400u
#define LPTIM1_ISR         REG32(LPTIM1_BASE + 0x00u)
#define LPTIM1_ICR         REG32(LPTIM1_BASE + 0x04u)
#define LPTIM_ICR_ARRMCF   (1u << 1)

/* RCC (non-secure alias) */
#define RCC_BASE           0x44020C00u
#define RCC_APB3RSTR       REG32(RCC_BASE + 0x080u)
#define RCC_APB3ENR        REG32(RCC_BASE + 0x0A8u)
#define RCC_APB3_LPTIM1    (1u << 11)

/* NVIC */
#define LPTIM1_IRQn        66u
#define NVIC_ICER(n)       REG32(0xE000E180u + 4u * (n))
#define NVIC_ICPR(n)       REG32(0xE000E280u + 4u * (n))
#define IRQ_WORD           (LPTIM1_IRQn / 32u)
#define IRQ_BIT            (1u << (LPTIM1_IRQn % 32u))

static inline void barrier(void)
{
    __asm volatile ("dsb 0xF\n\tisb 0xF" ::: "memory");
}

void lptim1_stop(void)
{
    /* Stop the CPU taking further LPTIM1 interrupts first. */
    NVIC_ICER(IRQ_WORD) = IRQ_BIT;
    barrier();

    /* Workaround for st-stm32h5-523-lptim-stuck-interrupt-on-disable
     * (ES0621 rev 3, section 2.10.1): do not clear LPTIM_CR.ENABLE, which
     * near an interrupt can freeze the wake-up request and block Stop entry.
     * Reset the whole peripheral through RCC instead; this also clears ISR,
     * DIER and the counter. */
    RCC_APB3RSTR |= RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;
    RCC_APB3RSTR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;

    /* Gate the bus clock; LPTIM1 is no longer used. */
    RCC_APB3ENR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3ENR;

    /* Drop any interrupt latched before the reset. */
    NVIC_ICPR(IRQ_WORD) = IRQ_BIT;
    barrier();
}

void LPTIM1_IRQHandler(void)
{
    /* Clear ARRM through ICR (not by toggling DIER; see
     * st-stm32h5-523-lptim-dier-write-clears-flag, ES0621 rev 3, 2.10.3). */
    LPTIM1_ICR = LPTIM_ICR_ARRMCF;
    (void)LPTIM1_ISR;   /* make sure the clear reached the peripheral */
    barrier();          /* before return, so the IRQ does not re-pend */
}
