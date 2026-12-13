# STM32F407VG (silicon revision 6): register-level PD12 blink

## Errata check for this chip and revision

I looked up the known silicon errata for STM32F405/407/415/417 at silicon revision 6 (source: ST errata sheet ES0182 rev 19, 2026-07-17), for the GPIO and RCC peripherals this program uses.

**Applies to this code: `st-stm32f4-clock-delay-after-clock-enable` (ES0182 section 2.2.13)**, "Peripheral registers not usable right after enabling its RCC clock". It affects all revisions, including 6, and has not been fixed.

- What goes wrong: "After a peripheral clock is enabled in RCC, the peripheral becomes active only a few bus cycles later, so an immediate register access may be lost."
- What triggers it: "A peripheral clock is enabled in RCC" and "The peripheral's registers are accessed immediately afterwards".
- How to work around it: "Execute a DSB after the RCC enable write, or insert NOPs: 2 for an AHB peripheral, 1 + AHB/APB prescaler for an APB peripheral, or do a dummy read of a register of that peripheral right after enabling the clock."

The naive version of this program hits that exact trigger. It sets `RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;` and writes `GPIOD->MODER` on the next line. If that `MODER` write is lost, PD12 stays an input and the LED never lights. The code below does two things after the enable: a `__DSB()` (Data Synchronization Barrier, an instruction that makes the CPU wait until every earlier memory write has finished), and a read-back of `RCC->AHB1ENR`. That is the same pattern ST's own `__HAL_RCC_GPIOD_CLK_ENABLE()` macro uses.

**Came up in the search, but do not affect this program:**

- `st-stm32f4-dma-dma2-concurrent-ahb-apb2-corruption` (ES0182 section 2.2.19): if DMA2 writes to GPIO registers through its peripheral port while APB2 requests are also running, it can repeat those writes. This program uses no DMA. It only matters if you later drive GPIO from DMA2. In that case the fix is to "use the DMA2 memory port".
- `st-stm32f4-exti-exti-ph10-pi10` (ES0182 section 2.2.10): selecting PH10 or PI10 for EXTI10 actually enables PH2 or PI2. This program uses no EXTI (external interrupt) lines.
- `st-stm32f4-rtc-pc13-disturbs-lse`: toggling PC13 can disturb the LSE crystal (the 32.768 kHz low-speed external oscillator). This program toggles PD12, not PC13.
- The other RCC-related entries are about SDIO, IWDG (independent watchdog) and changing APB prescalers during DMA. None of them is used here.

A note on revision 6: ES0182 says it has the "Same REV_ID as revision 5 (ES0182 Table 2); the package marking tells them apart." Reading `DBGMCU->IDCODE` at run time cannot tell revision 5 from revision 6. For this program that makes no difference, because every erratum above applies to both.

## Assumptions

- The core runs from the reset clock: HSI (the 16 MHz internal RC oscillator), with no PLL. The CMSIS `SystemInit()` in `system_stm32f4xx.c` leaves it that way. If your startup switches to the PLL (for example 168 MHz), change `CPU_HZ`.
- The 500 ms delay is a busy-wait on the Cortex-M4 DWT cycle counter. DWT is the core's Data Watchpoint and Trace unit, and `CYCCNT` counts one per CPU clock cycle. The CPU still just spins in a loop, as you asked. But unlike an empty `for` loop, the timing does not depend on the compiler's optimization level or on flash wait states. A plain counted-loop version is given at the end.
- PD12 is the green LED (LD4) on the STM32F4DISCOVERY board.

## main.c

```c
/*
 * main.c - bare-metal PD12 blink for STM32F407VG (silicon revision 6)
 *
 * Only the CMSIS device header is used (no HAL, no LL).
 * Build with -DSTM32F407xx so that stm32f4xx.h pulls in stm32f407xx.h.
 */
#include <stdint.h>
#include "stm32f4xx.h"

/* Core clock after reset: HSI = 16 MHz (no PLL configured). */
#define CPU_HZ          16000000UL
#define HALF_PERIOD_MS  500UL
#define LED_PIN         12U            /* PD12 (green LED LD4 on STM32F4DISCOVERY) */

/* --- Busy-wait delay based on the DWT cycle counter --------------------- */

static void cycle_counter_init(void)
{
    /* TRCENA must be set before the DWT unit can be used. */
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0U;
    DWT->CTRL  |= DWT_CTRL_CYCCNTENA_Msk;   /* start counting CPU cycles */
}

static void delay_ms(uint32_t ms)
{
    const uint32_t cycles_per_ms = CPU_HZ / 1000UL;

    while (ms--) {
        const uint32_t start = DWT->CYCCNT;
        /* Unsigned subtraction stays correct when CYCCNT wraps around. */
        while ((DWT->CYCCNT - start) < cycles_per_ms) {
            /* busy wait */
        }
    }
}

/* --- GPIO setup ----------------------------------------------------------- */

static void led_init(void)
{
    /* 1. Enable the GPIOD clock (GPIOD sits on the AHB1 bus). */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;

    /* Workaround for st-stm32f4-clock-delay-after-clock-enable
     * (ES0182 rev 19, section 2.2.13): GPIOD only becomes active a few
     * bus cycles after its clock is enabled, so a register write made
     * immediately afterwards may be lost. Wait for the enable write to
     * complete (DSB), then read the register back, before touching GPIOD.
     */
    __DSB();
    (void)RCC->AHB1ENR;

    /* 2. PD12 as general-purpose output: MODER12 = 01. */
    GPIOD->MODER &= ~GPIO_MODER_MODER12;
    GPIOD->MODER |=  GPIO_MODER_MODER12_0;

    /* 3. Push-pull output type: OT12 = 0. */
    GPIOD->OTYPER &= ~GPIO_OTYPER_OT_12;

    /* 4. Low speed is plenty for an LED: OSPEEDR12 = 00. */
    GPIOD->OSPEEDR &= ~GPIO_OSPEEDER_OSPEEDR12;

    /* 5. No pull-up / pull-down: PUPDR12 = 00. */
    GPIOD->PUPDR &= ~GPIO_PUPDR_PUPDR12;

    /* 6. Start with the LED off (BSRR upper half = reset bits). */
    GPIOD->BSRR = (1UL << (LED_PIN + 16U));
}

/* --- main ------------------------------------------------------------------ */

int main(void)
{
    led_init();
    cycle_counter_init();

    for (;;) {
        /* Toggle PD12 through BSRR: set if currently low, reset if high.
         * BSRR writes are atomic, so no read-modify-write of ODR is needed. */
        if (GPIOD->ODR & (1UL << LED_PIN)) {
            GPIOD->BSRR = (1UL << (LED_PIN + 16U));   /* reset -> LED off */
        } else {
            GPIOD->BSRR = (1UL << LED_PIN);           /* set   -> LED on  */
        }

        delay_ms(HALF_PERIOD_MS);
    }
}
```

## How each register is used

| Register | Bits written | Effect |
|---|---|---|
| `RCC->AHB1ENR` | `GPIODEN` = 1 | Turns on the clock for GPIO port D. Until then, the port ignores writes. |
| `GPIOD->MODER` | `MODER12[1:0]` = `01` | Mode of pin 12: `00` input, `01` general-purpose output, `10` alternate function, `11` analog. |
| `GPIOD->OTYPER` | `OT12` = 0 | Output type: 0 is push-pull (the pin actively drives both high and low), 1 is open-drain (it only pulls low). |
| `GPIOD->OSPEEDR` | `OSPEEDR12` = `00` | Slew rate (how fast the pin's edges rise and fall). Low speed reduces EMI (electromagnetic interference) and is plenty for an LED. |
| `GPIOD->PUPDR` | `PUPDR12` = `00` | No internal pull-up or pull-down resistor. A push-pull output doesn't need one. |
| `GPIOD->BSRR` | bit 12 or bit 28 | Bit set/reset register. Writing bit *n* drives pin *n* high, and writing bit *n*+16 drives it low. This happens in a single store that cannot be interrupted halfway (atomic), unlike `ODR ^= ...`. |
| `GPIOD->ODR` | read only | Output data register. The code reads it to see the pin's current output level. |

## Alternative: plain counted busy loop

If you want the simplest possible delay, without DWT, replace `delay_ms()` and drop `cycle_counter_init()`. The count below is only a rough figure for 16 MHz HSI. The real time depends on the compiler, the optimization level and flash wait states, so calibrate it with a stopwatch or a scope.

```c
/* Roughly 500 ms at 16 MHz with GCC -O0..-O2: about 4 cycles per iteration.
 * 'volatile' keeps the compiler from deleting the empty loop. */
#define LOOPS_500MS  2000000UL

static void delay_500ms(void)
{
    for (volatile uint32_t i = 0; i < LOOPS_500MS; i++) {
        /* busy wait */
    }
}
```

The errata workaround in `led_init()` stays the same whichever delay you use.
