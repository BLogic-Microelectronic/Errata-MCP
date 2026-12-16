/* DAC1 channel 1 init for STM32U073RC (rev A): normal mode, buffer off, PA4. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)        (*(volatile uint32_t *)(uintptr_t)(addr))

/* RCC */
#define RCC_BASE           0x40021000UL
#define RCC_IOPENR         REG32(RCC_BASE + 0x4CUL)
#define RCC_APBENR1        REG32(RCC_BASE + 0x58UL)
#define RCC_IOPENR_GPIOAEN (1UL << 0)
#define RCC_APBENR1_DAC1EN (1UL << 29)

/* GPIOA */
#define GPIOA_BASE         0x50000000UL
#define GPIOA_MODER        REG32(GPIOA_BASE + 0x00UL)
#define GPIOA_PUPDR        REG32(GPIOA_BASE + 0x0CUL)

/* DAC1 */
#define DAC1_BASE          0x40007400UL
#define DAC_CR             REG32(DAC1_BASE + 0x00UL)
#define DAC_DHR12R1        REG32(DAC1_BASE + 0x08UL)
#define DAC_MCR            REG32(DAC1_BASE + 0x3CUL)
#define DAC_CR_EN1         (1UL << 0)
#define DAC_CR_CH1_MASK    0x0000FFFFUL          /* all channel-1 bits of DAC_CR */
#define DAC_MCR_MODE1_MASK (7UL << 0)
#define DAC_MCR_MODE1_NORMAL_NOBUF_PIN (2UL << 0) /* 010: normal, buffer off, to pin */

void dac1_init(uint16_t initial)
{
    /* Clocks; read back so the enable takes effect before first access. */
    RCC_IOPENR  |= RCC_IOPENR_GPIOAEN;
    (void)RCC_IOPENR;
    RCC_APBENR1 |= RCC_APBENR1_DAC1EN;
    (void)RCC_APBENR1;

    /* PA4 analog, no pull. */
    GPIOA_MODER |= (3UL << (4U * 2U));
    GPIOA_PUPDR &= ~(3UL << (4U * 2U));

    /* Channel 1 disabled, no trigger/DMA/wave. */
    DAC_CR &= ~DAC_CR_CH1_MASK;

    /* Workaround for st-stm32u0-073-083-mode-before-init-invalid-output
     * (ES0602 rev 3, section 2.4.1): write a data register before MODE. */
    DAC_DHR12R1 = (uint32_t)(initial & 0x0FFFU);

    DAC_MCR = (DAC_MCR & ~DAC_MCR_MODE1_MASK) | DAC_MCR_MODE1_NORMAL_NOBUF_PIN;

    /* Enable; with no trigger, DHR1 is moved to DOR1 one APB clock later. */
    DAC_CR |= DAC_CR_EN1;

    /* Wait out tWAKEUP (a few us) before the output is relied on. */
    for (volatile uint32_t i = 0; i < 200U; i++) {
    }
}
