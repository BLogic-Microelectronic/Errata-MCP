# STM32F407VG (silicon rev 6): bare-metal PD12 blink with CMSIS registers only

## What the program does

1. **Enables the GPIOD clock.** On STM32 parts every peripheral is switched off after reset to save power. Its registers do nothing until its clock is turned on in the RCC (Reset and Clock Control) block. GPIOD sits on the AHB1 bus (the fast internal bus), so the enable bit is `RCC_AHB1ENR_GPIODEN` in `RCC->AHB1ENR`.
2. **Waits for the clock to take effect** (silicon erratum, see below).
3. **Configures PD12 as a push-pull output:**
   - `MODER` (mode register), 2 bits per pin: `01` = general-purpose output.
   - `OTYPER` (output type register), 1 bit per pin: `0` = push-pull. Push-pull means the pin actively drives both high and low (as opposed to open-drain, which can only pull low).
   - `OSPEEDR` (output speed), 2 bits per pin: `00` = low speed. That is plenty for an LED and gives the least electrical noise.
   - `PUPDR` (pull-up/pull-down), 2 bits per pin: `00` = no internal pull resistor. A pushed output doesn't need one.
4. **Toggles PD12 about every 500 ms** in a busy loop in `main`. On the STM32F4-Discovery board, PD12 is the green LED (LD4).

To toggle, the code writes `BSRR` (bit set/reset register). Writing a 1 to bit *n* sets pin *n*, and writing a 1 to bit *n+16* resets it. The write is atomic, so it can't corrupt other pins of port D the way a read-modify-write of `ODR` could if an interrupt changed `ODR` in between.

### Timing

After reset the STM32F407 runs from the internal 16 MHz HSI RC oscillator (HSI = high-speed internal), and this program never changes that. A plain `for` loop counting to a number has timing that depends on the compiler and its optimisation level. So the busy wait polls the Cortex-M4's own SysTick timer instead. SysTick is a 24-bit down-counter that every Cortex-M core has. It is loaded with 16000 - 1, so it wraps once per millisecond at 16 MHz. Its `COUNTFLAG` bit is polled; no interrupt is used. The CPU still just spins in `main`, so it is still a busy loop, but 500 ms is accurate to the HSI tolerance (about ±1 %) at any optimisation level. If your startup code or `SystemInit()` switches to the PLL, change `CPU_CLOCK_HZ` to match.

## Silicon errata checked (ES0182 rev 19, revision 6)

I checked the GPIO and RCC errata for the STM32F405/407 family at silicon revision 6:

| Erratum | Applies here? | What the code does |
|---|---|---|
| `st-stm32f4-clock-delay-after-clock-enable`: *Peripheral registers not usable right after enabling its RCC clock* (ES0182 §2.2.13). The erratum sheet says: "After a peripheral clock is enabled in RCC, the peripheral becomes active only a few bus cycles later, so an immediate register access may be lost." It affects all revisions, 6 included, and has no fix in silicon. | **Yes.** The `GPIOD->MODER` write comes straight after the `RCC->AHB1ENR` write. | A `__DSB()` (Data Synchronization Barrier) right after enabling the clock. This is the first workaround the erratum lists: "Execute a DSB after the RCC enable write". A DSB stalls the CPU until every earlier memory write has completed, so the RCC write has landed before the GPIO is touched. The erratum also lists two alternatives: 2 NOPs for an AHB peripheral, or a dummy read of a register of that peripheral. |
| `st-stm32f4-dma-dma2-concurrent-ahb-apb2-corruption`: DMA2 can repeat AHB transfers, which corrupts DMA writes to GPIO registers (§2.2.19). | No, because there is no DMA. | If you later drive GPIO with DMA2, route it through the DMA2 memory port. |
| `st-stm32f4-exti-exti-ph10-pi10`: selecting PH10/PI10 for EXTI10 actually enables PH2/PI2 (§2.2.10). | No, because there are no EXTI interrupts and port D is used. | None needed. |

Note: revision 6 has the same `REV_ID` in `DBGMCU->IDCODE` as revision 5 (ES0182 Table 2). Only the package marking tells them apart, so software can't detect it. The workaround above is harmless on every revision anyway.

## main.c

```c
/*
 * main.c - Bare-metal LED blink for STM32F407VG (silicon revision 6)
 *
 * PD12 (green LED LD4 on STM32F4-Discovery) toggles about every 500 ms.
 * Only the CMSIS device header is used: no HAL, no LL.
 *
 * Clock: the reset default, HSI 16 MHz, used directly as SYSCLK
 * (AHB prescaler = 1). The code changes no clock settings.
 */

#include <stdint.h>
#include "stm32f4xx.h"   /* define STM32F407xx in the build, e.g. -DSTM32F407xx */

#define CPU_CLOCK_HZ   16000000UL   /* HSI after reset; change if the PLL is enabled */
#define LED_PIN        12U          /* PD12 */
#define BLINK_HALF_MS  500U         /* time between toggles */

/*
 * Busy-wait for 'ms' milliseconds using SysTick in polling mode
 * (no interrupt). SysTick counts down from LOAD to 0 at the core clock;
 * COUNTFLAG is set each time it wraps and is cleared by reading CTRL.
 */
static void delay_ms(uint32_t ms)
{
    SysTick->LOAD = (CPU_CLOCK_HZ / 1000UL) - 1UL;   /* 1 ms period: 16000 - 1 */
    SysTick->VAL  = 0UL;                             /* any write clears the counter and COUNTFLAG */
    SysTick->CTRL = SysTick_CTRL_CLKSOURCE_Msk       /* clock = processor clock (HCLK) */
                  | SysTick_CTRL_ENABLE_Msk;         /* start counting, TICKINT = 0: no interrupt */

    while (ms--)
    {
        while ((SysTick->CTRL & SysTick_CTRL_COUNTFLAG_Msk) == 0UL)
        {
            /* spin until the counter wraps (1 ms elapsed) */
        }
    }

    SysTick->CTRL = 0UL;                             /* stop SysTick */
}

int main(void)
{
    /* 1. Enable the GPIOD peripheral clock (GPIOD is on AHB1). */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;

    /* Workaround for st-stm32f4-clock-delay-after-clock-enable
     * (ES0182 rev 19, section 2.2.13): the peripheral becomes active only
     * a few bus cycles after its RCC enable bit is set, so an immediate
     * register access may be lost. The DSB makes sure the RCC write has
     * completed before the first GPIOD access below. */
    __DSB();

    /* 2. PD12 = general-purpose output (MODER12 = 01). */
    GPIOD->MODER &= ~(3UL << (LED_PIN * 2U));        /* clear both mode bits */
    GPIOD->MODER |=  (1UL << (LED_PIN * 2U));        /* 01: output */

    /* 3. Push-pull output type (OT12 = 0). */
    GPIOD->OTYPER &= ~(1UL << LED_PIN);

    /* 4. Low output speed (OSPEEDR12 = 00); enough for an LED. */
    GPIOD->OSPEEDR &= ~(3UL << (LED_PIN * 2U));

    /* 5. No pull-up / pull-down (PUPDR12 = 00). */
    GPIOD->PUPDR &= ~(3UL << (LED_PIN * 2U));

    /* Start with the LED off: BSRR bit (16 + n) resets pin n. */
    GPIOD->BSRR = (1UL << (LED_PIN + 16U));

    /* 6. Toggle forever. */
    for (;;)
    {
        if (GPIOD->ODR & (1UL << LED_PIN))
        {
            GPIOD->BSRR = (1UL << (LED_PIN + 16U));  /* pin is high: reset it (LED off) */
        }
        else
        {
            GPIOD->BSRR = (1UL << LED_PIN);          /* pin is low: set it (LED on) */
        }

        delay_ms(BLINK_HALF_MS);                     /* about 500 ms busy wait */
    }
}
```

### Build notes

- Define the device so that `stm32f4xx.h` pulls in the right register map, e.g. `-DSTM32F407xx`.
- Link this with the usual CMSIS startup file (`startup_stm32f407xx.s`) and a linker script. The startup file calls `SystemInit()` from `system_stm32f4xx.c`. In the stock CMSIS version, that function only resets the RCC to defaults (and enables the FPU), so the core stays on HSI 16 MHz and `CPU_CLOCK_HZ` is correct. If your `SystemInit()` sets up the PLL (e.g. 168 MHz), set `CPU_CLOCK_HZ` to that frequency, or use `SystemCoreClock` after calling `SystemCoreClockUpdate()`. Note that the 24-bit SysTick still fits, since 168000 - 1 < 2^24.
- Example compiler flags: `arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 -DSTM32F407xx -O2 ...`
