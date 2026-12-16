/* DAC1 channel 1 init for STM32U073RC (rev A): normal mode, buffer off, PA4. */
#include <stdint.h>

#define REG32(addr) (*(volatile uint32_t *)(addr))

/* RCC */
#define RCC_BASE        0x40021000UL
#define RCC_IOPENR      REG32(RCC_BASE + 0x34U)
#define RCC_APBENR1     REG32(RCC_BASE + 0x3CU)
#define RCC_IOPENR_GPIOAEN   (1UL << 0)
#define RCC_APBENR1_DAC1EN   (1UL << 29)

/* GPIOA */
#define GPIOA_BASE      0x50000000UL
#define GPIOA_MODER     REG32(GPIOA_BASE + 0x00U)
#define GPIOA_PUPDR     REG32(GPIOA_BASE + 0x0CU)

/* DAC1 */
#define DAC1_BASE       0x40007400UL
#define DAC_CR          REG32(DAC1_BASE + 0x00U)
#define DAC_DHR12R1     REG32(DAC1_BASE + 0x08U)
#define DAC_MCR         REG32(DAC1_BASE + 0x3CU)
#define DAC_CR_EN1           (1UL << 0)
#define DAC_CR_CH1_MASK      0xFFFFUL           /* all channel 1 bits in DAC_CR */
#define DAC_MCR_MODE1_MASK   (7UL << 0)
#define DAC_MCR_MODE1_NORMAL_NOBUF_PIN (2UL << 0) /* 010: normal, buffer off, pin */

void dac1_init(uint16_t initial)
{
    /* Clocks */
    RCC_IOPENR  |= RCC_IOPENR_GPIOAEN;
    RCC_APBENR1 |= RCC_APBENR1_DAC1EN;
    (void)RCC_APBENR1;                    /* read back: ensure clock is active */

    /* PA4 analog, no pull */
    GPIOA_MODER |= (3UL << (4U * 2U));
    GPIOA_PUPDR &= ~(3UL << (4U * 2U));

    /* Channel 1 disabled, no trigger/DMA/wave */
    DAC_CR &= ~DAC_CR_CH1_MASK;

    /* Workaround for st-stm32u0-073-083-mode-before-init-invalid-output
     * (ES0602 rev 3, section 2.4.1): write a data register before
     * programming MODE in DAC_MCR. */
    DAC_DHR12R1 = (uint32_t)(initial & 0x0FFFU);

    DAC_MCR = (DAC_MCR & ~DAC_MCR_MODE1_MASK) | DAC_MCR_MODE1_NORMAL_NOBUF_PIN;

    /* Enable channel 1; with TEN1=0 DHR12R1 moves to DOR1 automatically. */
    DAC_CR |= DAC_CR_EN1;
}
