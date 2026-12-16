/* STM32U073RC (rev A) - DAC1 channel 1, normal mode, buffer off, PA4. */
#include <stdint.h>
#include <stdbool.h>

#define REG32(a)          (*(volatile uint32_t *)(a))

/* RCC */
#define RCC_BASE          0x40021000u
#define RCC_IOPENR        REG32(RCC_BASE + 0x4Cu)
#define RCC_APBENR1       REG32(RCC_BASE + 0x58u)
#define RCC_IOPENR_GPIOAEN (1u << 0)
#define RCC_APBENR1_DAC1EN (1u << 29)

/* GPIOA */
#define GPIOA_BASE        0x50000000u
#define GPIOA_MODER       REG32(GPIOA_BASE + 0x00u)
#define GPIOA_PUPDR       REG32(GPIOA_BASE + 0x0Cu)

/* DAC1 */
#define DAC1_BASE         0x40007400u
#define DAC_CR            REG32(DAC1_BASE + 0x00u)
#define DAC_DHR12R1       REG32(DAC1_BASE + 0x08u)
#define DAC_MCR           REG32(DAC1_BASE + 0x3Cu)
#define DAC_CR_EN1        (1u << 0)
#define DAC_CR_CH1_MASK   0x0000FFFFu      /* all channel-1 control bits */
#define DAC_MCR_MODE1_MASK (7u << 0)
#define DAC_MCR_MODE1_NORMAL_EXT_NOBUF (2u << 0) /* normal, ext pin, buffer off */

void dac1_init(uint16_t initial)
{
    /* Clocks; read back so the enable has taken effect before access. */
    RCC_IOPENR  |= RCC_IOPENR_GPIOAEN;
    (void)RCC_IOPENR;
    RCC_APBENR1 |= RCC_APBENR1_DAC1EN;
    (void)RCC_APBENR1;

    /* PA4 analog, no pull. */
    GPIOA_PUPDR &= ~(3u << (4u * 2u));
    GPIOA_MODER |=  (3u << (4u * 2u));

    /* Channel must be disabled while MODE1 is written. */
    DAC_CR &= ~DAC_CR_CH1_MASK;

    /* Errata workaround: perform a DAC register write before programming
     * MODE1, otherwise the analog output can be invalid. Loading the data
     * holding register serves as that write. */
    DAC_DHR12R1 = (uint32_t)(initial & 0x0FFFu);

    DAC_MCR = (DAC_MCR & ~DAC_MCR_MODE1_MASK) | DAC_MCR_MODE1_NORMAL_EXT_NOBUF;

    /* Enable, no trigger: DHR -> DOR transfers one APB clock later. */
    DAC_CR |= DAC_CR_EN1;
    DAC_DHR12R1 = (uint32_t)(initial & 0x0FFFu);
}
