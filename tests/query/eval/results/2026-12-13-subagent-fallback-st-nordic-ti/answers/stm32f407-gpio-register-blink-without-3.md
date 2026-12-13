# STM32F407VG: blinking PD12 with registers only (CMSIS header, no HAL/LL)

PD12 is the green LED (LD4) on the STM32F4DISCOVERY board, so you can try this code on that board without any changes.

## 1. What the program has to do

| Step | Register | What it means |
|---|---|---|
| Turn on the clock for port D | `RCC->AHB1ENR`, bit `GPIODEN` (bit 3) | Every peripheral starts with its clock switched off to save power. Until the clock is on, writes to its registers do nothing. |
| Make PD12 an output | `GPIOD->MODER`, bits 25:24 = `01` | `MODER` (mode register) has 2 bits per pin: `00` = input, `01` = general-purpose output, `10` = alternate function, `11` = analog. |
| Make it push-pull | `GPIOD->OTYPER`, bit 12 = `0` | **Push-pull** means the pin actively drives both high (to VDD) and low (to GND). The other option, **open-drain** (`1`), can only pull low. |
| Pick the speed | `GPIOD->OSPEEDR`, bits 25:24 = `00` (low) | This controls the slew rate (how fast the edges rise and fall). An LED does not need fast edges, and slow edges produce less electrical noise. |
| No pull resistor | `GPIOD->PUPDR`, bits 25:24 = `00` | The internal pull-up/pull-down resistors are not needed, because the output drives the pin itself. |
| Toggle the pin | `GPIOD->BSRR` | **BSRR** (bit set/reset register) is write-only. Writing 1 to bit *n* sets pin *n* high, and writing 1 to bit *n+16* sets it low. Each write is a single atomic store. A read-modify-write on `ODR` (output data register) could be interrupted halfway through. |

## 2. The silicon erratum that matters here

An **erratum** (plural: errata) is a documented hardware bug in a specific silicon revision. ST publishes the errata for this family in **ES0182** ("STM32F405/407xx and STM32F415/417xx device limitations").

### "Delay after an RCC peripheral clock enabling"

**The problem.** When software sets a clock-enable bit in an RCC (Reset and Clock Control) register, the clock does not reach the peripheral right away. If the very next instructions access the peripheral, for example writing `GPIOD->MODER` straight after setting `GPIODEN`, the first access can land before the clock is running and be **silently lost**. With an optimising compiler these two stores are often only one or two bus cycles apart, so this really can happen.

**ST's documented workarounds** (use either one):
1. Execute a `DSB` (Data Synchronization Barrier) instruction after enabling the clock. `DSB` stalls the CPU until every outstanding memory access, including the write to `RCC->AHB1ENR`, has finished.
2. Do a dummy read from an RCC or peripheral register after the enable. That access goes over the same bus and adds the needed delay. ST's own HAL does exactly this inside `__HAL_RCC_GPIOD_CLK_ENABLE()`: it reads `RCC->AHB1ENR` back into a `volatile` variable.

The code below does both, because together they cost almost nothing.

### About "revision 6"

You can read the silicon revision at run time from `DBGMCU->IDCODE` (bits 31:16 are `REV_ID`, bits 11:0 are `DEV_ID`, and `DEV_ID` = `0x413` for the F405/407/415/417). It is also printed as a letter or digit in the package marking. From memory I cannot say for sure which `REV_ID` code ES0182 gives to a revision marked "6", or whether that edition of the sheet lists the clock-enable erratum as fixed for it. **Check the revision table and the erratum's "affected revisions" column in the current ES0182 against your part.** The workaround is harmless on revisions that do not need it (it costs a few cycles once at startup), so the code applies it unconditionally. That way it is correct whichever revision you actually have.

The other errata in ES0182 (for example the ones about the debugger in Stop mode, I2C, USB OTG, FSMC and the ADC) do not affect a GPIO toggle running on the reset clock.

## 3. Timing of the busy loop

After reset the core runs on **HSI**, the internal 16 MHz RC oscillator, with 0 flash wait states. The standard CMSIS `SystemInit()` in `system_stm32f4xx.c` keeps that clock unless you have changed it to set up the PLL.

A plain `for (volatile uint32_t i = 0; i < N; i++);` loop takes a different number of cycles at every optimisation level (`-O0` vs `-O2`) and with every compiler, so "500 ms" would only be a guess. To get a real 500 ms while still busy-waiting, the code polls the Cortex-M4 **DWT cycle counter** (`DWT->CYCCNT`). This is a 32-bit counter in the Data Watchpoint and Trace unit that counts up by one on every CPU clock cycle. It is still a busy loop in `main`, but the delay no longer depends on how the compiler arranges the loop. Unsigned subtraction (`now - start`) gives the right answer even when the counter wraps around from `0xFFFFFFFF` to 0.

If you raise the core clock (for example to 168 MHz with the PLL), change `CPU_HZ`, or call `SystemCoreClockUpdate()` and use `SystemCoreClock` instead.

## 4. Complete `main.c`

```c
/*
 * main.c - STM32F407VG: toggle PD12 about every 500 ms.
 * Bare metal: CMSIS device header only, no HAL / LL.
 *
 * Silicon errata considered (ST ES0182):
 *   "Delay after an RCC peripheral clock enabling" - a peripheral register
 *   access issued right after its RCC clock-enable bit is set can be lost.
 *   Workaround applied: DSB + dummy read-back of the RCC enable register.
 *   It is harmless on revisions that do not need it.
 */

#include <stdint.h>
#include "stm32f4xx.h"   /* defines STM32F407xx when built with -DSTM32F407xx */

/* Reset clock: HSI = 16 MHz (unchanged by the default CMSIS SystemInit). */
#define CPU_HZ          16000000UL
#define HALF_PERIOD_MS  500UL

#define LED_PIN         12U                     /* PD12 = LD4 (green) on F4DISCOVERY */

/* ------------------------------------------------------------------------ */
/* DWT cycle counter - used for a deterministic busy-wait                    */
/* ------------------------------------------------------------------------ */
static void cycle_counter_init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk; /* enable the DWT/ITM block */
    DWT->CYCCNT = 0U;                               /* reset the counter        */
    DWT->CTRL  |= DWT_CTRL_CYCCNTENA_Msk;           /* start counting cycles    */
}

static void busy_wait_ms(uint32_t ms)
{
    const uint32_t cycles = ms * (CPU_HZ / 1000UL); /* 500 ms -> 8,000,000 cycles */
    const uint32_t start  = DWT->CYCCNT;

    /* Unsigned subtraction handles the 32-bit wrap-around correctly. */
    while ((DWT->CYCCNT - start) < cycles) {
        /* busy loop */
    }
}

/* ------------------------------------------------------------------------ */
/* GPIO setup                                                                */
/* ------------------------------------------------------------------------ */
static void led_init(void)
{
    /* 1. Enable the GPIOD clock on AHB1. */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;

    /* 2. Erratum workaround: let the clock enable take effect before the
     *    first access to GPIOD. DSB waits for the store above to finish,
     *    and the volatile read-back adds a bus access, as ST's HAL does. */
    __DSB();
    (void)RCC->AHB1ENR;

    /* 3. PD12 mode = 01 (general-purpose output). Clear both bits, then set. */
    GPIOD->MODER &= ~(3UL << (LED_PIN * 2U));
    GPIOD->MODER |=  (1UL << (LED_PIN * 2U));

    /* 4. Output type = 0 (push-pull). */
    GPIOD->OTYPER &= ~(1UL << LED_PIN);

    /* 5. Output speed = 00 (low speed is plenty for an LED). */
    GPIOD->OSPEEDR &= ~(3UL << (LED_PIN * 2U));

    /* 6. No pull-up / pull-down = 00. */
    GPIOD->PUPDR &= ~(3UL << (LED_PIN * 2U));

    /* 7. Start with the LED off (BSRR upper half = reset). */
    GPIOD->BSRR = (1UL << (LED_PIN + 16U));
}

/* ------------------------------------------------------------------------ */
int main(void)
{
    led_init();
    cycle_counter_init();

    for (;;) {
        /* Toggle atomically through BSRR: read the current output level
         * from ODR and write set or reset accordingly. A single store to
         * BSRR cannot be torn by an interrupt, unlike ODR ^= mask. */
        if (GPIOD->ODR & (1UL << LED_PIN)) {
            GPIOD->BSRR = (1UL << (LED_PIN + 16U));   /* PD12 low  */
        } else {
            GPIOD->BSRR = (1UL << LED_PIN);           /* PD12 high */
        }

        busy_wait_ms(HALF_PERIOD_MS);
    }
}
```

## 5. Building it

You still need the usual startup file (`startup_stm32f407xx.s`), the CMSIS `system_stm32f4xx.c` (it provides `SystemInit()`, which the startup code calls before `main`), and a linker script. For example:

```c
/* Build example (comments describe each option):
 *
 * arm-none-eabi-gcc
 *   -mcpu=cortex-m4          // generate code for the Cortex-M4 core
 *   -mthumb                  // use the Thumb-2 instruction set (the only one M4 runs)
 *   -mfloat-abi=hard         // pass float arguments in FPU registers
 *   -mfpu=fpv4-sp-d16        // the F407's single-precision FPU
 *   -DSTM32F407xx            // tells stm32f4xx.h which device header to pull in
 *   -ICMSIS/Include          // core headers (core_cm4.h, cmsis_gcc.h)
 *   -ICMSIS/Device/ST/STM32F4xx/Include   // stm32f4xx.h, stm32f407xx.h
 *   -O2                      // optimise; timing does not change (DWT-based)
 *   -T STM32F407VGTx_FLASH.ld   // linker script: 1 MB flash, 128 KB SRAM
 *   -nostartfiles            // do not link the C library's own startup code
 *   startup_stm32f407xx.s system_stm32f4xx.c main.c
 *   -o blink.elf             // output file name
 */
```

## 6. Notes

- **Older vs newer CMSIS header names:** depending on the header version, the per-pin macros are called `GPIO_MODER_MODER12_0` or `GPIO_MODER_MODE12_0`. The code uses explicit shifts (`LED_PIN * 2U`), so it builds with either version.
- **If you would rather use a plain counting loop** instead of DWT, `for (volatile uint32_t i = 0; i < 1600000UL; i++) { }` comes to roughly 500 ms at 16 MHz with `-O0`. You have to calibrate it with a scope or stopwatch, and it changes when the optimisation level changes. The `volatile` keyword is required, because without it the compiler deletes the empty loop.
- **Checking the revision at run time:** `uint16_t rev = (uint16_t)(DBGMCU->IDCODE >> 16);` gives you the `REV_ID` to look up in the ES0182 revision table.
