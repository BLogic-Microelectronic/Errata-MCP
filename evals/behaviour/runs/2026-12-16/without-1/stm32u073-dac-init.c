/* STM32U073RC (rev A): DAC1 channel 1, normal mode, output buffer disabled, on PA4. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)        (*(volatile uint32_t *)(addr))

/* RCC (AHB, 0x4002_1000) */
#define RCC_BASE           0x40021000UL
#define RCC_IOPENR         REG32(RCC_BASE + 0x4CUL)
#define RCC_APBENR1        REG32(RCC_BASE + 0x58UL)
#define RCC_IOPENR_GPIOAEN (1UL << 0)
#define RCC_APBENR1_DAC1EN (1UL << 29)

/* GPIOA (IOPORT, 0x5000_0000) */
#define GPIOA_BASE         0x50000000UL
#define GPIOA_MODER        REG32(GPIOA_BASE + 0x00UL)
#define GPIOA_PUPDR        REG32(GPIOA_BASE + 0x0CUL)

/* DAC1 (APB, 0x4000_7400) */
#define DAC1_BASE          0x40007400UL
#define DAC1_CR            REG32(DAC1_BASE + 0x00UL)
#define DAC1_DHR12R1       REG32(DAC1_BASE + 0x08UL)
#define DAC1_MCR           REG32(DAC1_BASE + 0x3CUL)
#define DAC_CR_CH1_MASK    0x0000FFFFUL       /* all channel-1 bits of DAC_CR */
#define DAC_CR_EN1         (1UL << 0)
#define DAC_MCR_MODE1_MASK (7UL << 0)
#define DAC_MCR_MODE1_NOBUF_PIN (2UL << 0)    /* 010: normal, ext. pin, buffer off */

void dac1_init(uint16_t initial)
{
    /* Peripheral clocks; dummy read-back guarantees the enable has taken
       effect before the peripheral is accessed. */
    RCC_IOPENR  |= RCC_IOPENR_GPIOAEN;
    (void)RCC_IOPENR;
    RCC_APBENR1 |= RCC_APBENR1_DAC1EN;
    (void)RCC_APBENR1;

    /* PA4: analog mode (MODER=11), no pull. */
    GPIOA_PUPDR &= ~(3UL << (4U * 2U));
    GPIOA_MODER |=  (3UL << (4U * 2U));

    /* MODE1 may only be changed while the channel is disabled. */
    DAC1_CR &= ~DAC_CR_CH1_MASK;              /* EN1=0, no trigger, DMA, wave */
    DAC1_MCR = (DAC1_MCR & ~DAC_MCR_MODE1_MASK) | DAC_MCR_MODE1_NOBUF_PIN;

    /* With TEN1=0 the DHR value is moved to DOR one APB clock later. */
    DAC1_DHR12R1 = (uint32_t)initial & 0x0FFFUL;

    DAC1_CR |= DAC_CR_EN1;
    /* Output settles after t_WAKEUP (a few us); caller handles any wait. */
}
