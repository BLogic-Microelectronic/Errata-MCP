/* STM32U073RC (rev A): DAC1 channel 1, normal mode, output buffer disabled, on PA4. */
#include <stdint.h>

#define REG32(addr)        (*(volatile uint32_t *)(addr))

/* RCC */
#define RCC_BASE           0x40021000u
#define RCC_IOPENR         REG32(RCC_BASE + 0x4Cu)
#define RCC_APBENR1        REG32(RCC_BASE + 0x58u)
#define RCC_IOPENR_GPIOAEN (1u << 0)
#define RCC_APBENR1_DAC1EN (1u << 29)

/* GPIOA */
#define GPIOA_BASE         0x50000000u
#define GPIOA_MODER        REG32(GPIOA_BASE + 0x00u)
#define GPIOA_PUPDR        REG32(GPIOA_BASE + 0x0Cu)

/* DAC1 */
#define DAC1_BASE          0x40007400u
#define DAC_CR             REG32(DAC1_BASE + 0x00u)
#define DAC_DHR12R1        REG32(DAC1_BASE + 0x08u)
#define DAC_MCR            REG32(DAC1_BASE + 0x3Cu)
#define DAC_CR_EN1         (1u << 0)
#define DAC_MCR_MODE1_Msk  (7u << 0)
#define DAC_MCR_MODE1_NORMAL_NOBUF_PIN (2u << 0) /* 010: normal, buffer off, external pin */

void dac1_init(uint16_t initial)
{
    /* Clocks: GPIOA and DAC1; dummy read-back lets the enable take effect. */
    RCC_IOPENR  |= RCC_IOPENR_GPIOAEN;
    RCC_APBENR1 |= RCC_APBENR1_DAC1EN;
    (void)RCC_APBENR1;

    /* PA4 as analog, no pull. */
    GPIOA_PUPDR &= ~(3u << (4u * 2u));
    GPIOA_MODER |=  (3u << (4u * 2u));

    /* Channel must be disabled while MODE1 is programmed. */
    DAC_CR &= ~DAC_CR_EN1;

    /* Workaround for st-stm32u0-073-083-mode-before-init-invalid-output
     * (ES0602 rev 3, section 2.4.1): write a data register before setting
     * a non-zero MODE in DAC_MCR, otherwise the analog output is invalid. */
    DAC_DHR12R1 = (uint32_t)(initial & 0x0FFFu);

    DAC_MCR = (DAC_MCR & ~DAC_MCR_MODE1_Msk) | DAC_MCR_MODE1_NORMAL_NOBUF_PIN;

    /* Enable channel 1; with TEN1 = 0, DHR12R1 moves to DOR1 one APB clock later. */
    DAC_CR |= DAC_CR_EN1;
}
