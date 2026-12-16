/* STM32H523CE (rev A): LPTIM1 1 s ARRM wake-up -- shutdown and IRQ handler.
 *
 * Errata (LPTIM, "device may remain stuck in LPTIM interrupt when entering
 * Stop mode"): clearing LPTIM_CR.ENABLE in a small window around an LPTIM
 * interrupt can freeze the LPTIM wake-up/interrupt line active, so the MCU
 * cannot enter Stop and keeps re-entering the ISR.
 * Workaround: never disable LPTIM by clearing ENABLE; reset the whole
 * peripheral through RCC (LPTIM1RST) instead.
 *
 * Non-secure aliases are used (TrustZone disabled, TZEN = 0).
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)          (*(volatile uint32_t *)(a))

/* LPTIM1 (APB3) */
#define LPTIM1_BASE       0x44004400UL
#define LPTIM1_ISR        REG32(LPTIM1_BASE + 0x00U)
#define LPTIM1_ICR        REG32(LPTIM1_BASE + 0x04U)
#define LPTIM_ISR_ARRM    (1UL << 1)
#define LPTIM_ICR_ARRMCF  (1UL << 1)

/* RCC */
#define RCC_BASE          0x44020C00UL
#define RCC_APB3RSTR      REG32(RCC_BASE + 0x080U)
#define RCC_APB3ENR       REG32(RCC_BASE + 0x0A8U)
#define RCC_APB3LPENR     REG32(RCC_BASE + 0x0D0U)
#define RCC_APB3_LPTIM1   (1UL << 11)

/* NVIC */
#define LPTIM1_IRQn       64U
#define NVIC_ICER(n)      REG32(0xE000E180UL + 4U * (n))
#define NVIC_ICPR(n)      REG32(0xE000E280UL + 4U * (n))
#define LPTIM1_IRQ_REG    (LPTIM1_IRQn >> 5)
#define LPTIM1_IRQ_BIT    (1UL << (LPTIM1_IRQn & 31U))

static inline void dsb_isb(void)
{
    __asm volatile ("dsb 0xF\n\tisb 0xF" ::: "memory");
}

void lptim1_stop(void)
{
    /* 1. Stop the CPU from taking the interrupt while we tear down. */
    NVIC_ICER(LPTIM1_IRQ_REG) = LPTIM1_IRQ_BIT;
    dsb_isb();

    /* 2. Errata workaround: do NOT clear LPTIM_CR.ENABLE. Pulse the RCC
     *    reset instead; it returns every LPTIM1 register (CR, DIER, ISR,
     *    CFGR, ARR...) to reset state and releases the wake-up line. */
    RCC_APB3RSTR |= RCC_APB3_LPTIM1;
    (void)RCC_APB3RSTR;                 /* make sure the reset is applied */
    RCC_APB3RSTR &= ~RCC_APB3_LPTIM1;

    /* 3. Gate the bus clock (run and low-power) - no longer needed. */
    RCC_APB3ENR   &= ~RCC_APB3_LPTIM1;
    RCC_APB3LPENR &= ~RCC_APB3_LPTIM1;
    (void)RCC_APB3ENR;

    /* 4. Drop any request latched before the reset so it cannot fire
     *    (or block Stop entry) if the IRQ is ever re-enabled. */
    NVIC_ICPR(LPTIM1_IRQ_REG) = LPTIM1_IRQ_BIT;
    dsb_isb();
}

void LPTIM1_IRQHandler(void)
{
    if ((LPTIM1_ISR & LPTIM_ISR_ARRM) != 0U) {
        LPTIM1_ICR = LPTIM_ICR_ARRMCF;
        /* Read back so the clear has reached the peripheral before the
         * exception returns (avoids a spurious re-entry). */
        (void)LPTIM1_ISR;
        __asm volatile ("dsb 0xF" ::: "memory");
    }
}
