/* STM32H523CE rev A - LPTIM1 periodic wake-up: shutdown and IRQ handler. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)            (*(volatile uint32_t *)(a))

/* LPTIM1 (APB3, non-secure alias) */
#define LPTIM1_BASE         0x44004400UL
#define LPTIM1_ISR          REG32(LPTIM1_BASE + 0x00U)
#define LPTIM1_ICR          REG32(LPTIM1_BASE + 0x04U)
#define LPTIM_ICR_ARRMCF    (1UL << 1)

/* RCC (non-secure alias) */
#define RCC_BASE            0x44020C00UL
#define RCC_APB3RSTR        REG32(RCC_BASE + 0x080U)
#define RCC_APB3ENR         REG32(RCC_BASE + 0x0A8U)
#define RCC_APB3LPENR       REG32(RCC_BASE + 0x0D0U)
#define RCC_APB3_LPTIM1     (1UL << 11)

void lptim1_stop(void)
{
    uint32_t primask;
    __asm volatile ("mrs %0, primask\n cpsid i" : "=r"(primask) :: "memory");

    /* Workaround for st-stm32h5-523-lptim-stuck-interrupt-on-disable
     * (ES0621 rev 3, section 2.10.1): never clear LPTIM_CR.ENABLE; pulse
     * LPTIM1RST instead. The reset also clears DIER/ISR, so no further
     * interrupt or wake-up request can be raised. */
    RCC_APB3RSTR |= RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;                      /* make sure the reset is applied */
    RCC_APB3RSTR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;

    /* Gate the bus clock in Run and low-power modes: the timer is no longer used. */
    RCC_APB3ENR   &= ~RCC_APB3_LPTIM1;
    RCC_APB3LPENR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3ENR;

    __asm volatile ("dsb\n isb" ::: "memory");
    __asm volatile ("msr primask, %0" :: "r"(primask) : "memory");
}

void LPTIM1_IRQHandler(void)
{
    /* Clear only through ICR. DIER is deliberately not touched here:
     * st-stm32h5-523-lptim-dier-write-clears-flag (ES0621 rev 3, section 2.10.3). */
    LPTIM1_ICR = LPTIM_ICR_ARRMCF;
    (void)LPTIM1_ISR;                        /* flush the write before exception return */
    __asm volatile ("dsb" ::: "memory");
}
