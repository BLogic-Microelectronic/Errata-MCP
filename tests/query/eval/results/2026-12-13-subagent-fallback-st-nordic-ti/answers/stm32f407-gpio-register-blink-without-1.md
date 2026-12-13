# STM32F407VG: blink PD12 with registers only (CMSIS header, no HAL/LL)

PD12 is the green LED on the STM32F4-Discovery board. The program below:

1. turns on the clock for GPIO port D in `RCC->AHB1ENR`,
2. waits out the RCC clock-enable erratum (explained below) before it touches any GPIOD register,
3. sets PD12 up as a push-pull output (an output that drives the pin both high and low), with low speed and no pull-up or pull-down,
4. toggles PD12 in an endless loop and waits about 500 ms between toggles with a busy loop. A busy loop is a loop that only burns CPU time.

## A note on "silicon revision 6"

I could not use the web or open files for this answer, so I worked from what I already know about this part. STMicroelectronics' errata sheet for the STM32F405/407/415/417 (ES0182) names silicon revisions by the code printed on the package and by the `REV_ID` field of `DBGMCU->IDCODE`. The revisions I know of are A, Z, Y, 1 and 2 (and later ones). **I don't know of a revision called "6" for this chip, so I can't check its erratum list.** Please check the marking on your chip and the current ES0182. The code reads `DBGMCU->IDCODE` into a variable so you can see the real `REV_ID` in a debugger.

The one erratum that matters for this program is the following. As far as I know it applies to every STM32F40x/41x revision, so the workaround is safe whatever revision you have.

### Erratum: delay after an RCC peripheral clock enable

From ES0182, "Delay after an RCC peripheral clock enabling": once a peripheral's clock is enabled in an `RCC->xxxENR` register, the clock only actually reaches the peripheral a few bus cycles later (2 AHB cycles for an AHB peripheral such as GPIOD). The Cortex-M4 can issue the next store before the enable has taken effect. If the very next instruction writes to `GPIOD->MODER`, that write can reach a peripheral that has no clock yet and be **silently lost**. PD12 then stays an input and the LED never lights.

The errata sheet gives these workarounds:

- execute a `DSB` instruction (Data Synchronization Barrier: the CPU waits until all earlier memory accesses have completed) after the clock enable, **or**
- do dummy reads before the first access to the peripheral, for example by reading the RCC enable register back.

The code does both: it reads `RCC->AHB1ENR` back into a `volatile` variable (this is what ST's own HAL does in `__HAL_RCC_GPIOD_CLK_ENABLE()`) and then calls `__DSB()`.

### Other errata that do not affect this program

The program changes neither the clocks nor the flash settings, uses no peripheral other than GPIO, and runs entirely from flash, so the errata about flash prefetch, the PLL, the I2C/SPI/USB peripherals and so on don't come into play. If you later raise the core clock (to 168 MHz, for example), set the flash wait states in `FLASH->ACR` before you switch the clock, and read the errata entries for the flash and the clock tree.

## How the 500 ms delay works

After reset the STM32F407 runs from HSI, the internal 16 MHz RC oscillator. Depending on its version, the `SystemInit()` in your CMSIS `system_stm32f4xx.c` either keeps HSI or (in the old Standard Peripheral Library version) switches to the PLL at 168 MHz. So the code does not assume a frequency. It calls `SystemCoreClockUpdate()`, which reads the RCC registers and stores the real core frequency in `SystemCoreClock`, and it computes the loop count from that.

A busy loop's speed depends on the compiler and the optimisation level. The loop below has a `volatile` counter (`volatile` tells the compiler that every read and write must really happen, so it cannot delete or shorten the loop) and a `__NOP()`. That loop takes roughly 4 to 6 cycles per pass with GCC at `-O1`/`-O2`, and roughly 10 to 15 at `-O0`. `LOOP_CYCLES_PER_ITER` is set for an optimised build. If your blink rate is clearly off, change that one constant. Since you asked for "about" 500 ms, this is enough; for exact timing you would poll the SysTick timer instead.

## Complete `main.c`

```c
/*
 * main.c - STM32F407VG: toggle PD12 about every 500 ms.
 * Bare metal, CMSIS device header only (no HAL / LL).
 *
 * Build with the CMSIS startup file (startup_stm32f407xx.s) and
 * system_stm32f4xx.c, with STM32F407xx defined (e.g. -DSTM32F407xx).
 */

#include <stdint.h>
#include "stm32f4xx.h"

#define LED_PIN               12U          /* PD12 = green LED on STM32F4-Discovery */
#define BLINK_HALF_PERIOD_MS  500U

/*
 * Approximate CPU cycles taken by one pass of the delay loop below.
 * About 4-6 with GCC -O1/-O2, about 10-15 with -O0. Adjust if needed.
 */
#define LOOP_CYCLES_PER_ITER  5U

/* Lets you read DBGMCU->IDCODE (REV_ID in bits 31:16) in a debugger. */
volatile uint32_t g_idcode;

static void gpiod_clock_enable(void)
{
    volatile uint32_t dummy;

    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;

    /*
     * Erratum (ES0182, "Delay after an RCC peripheral clock enabling"):
     * the clock reaches the peripheral only a few AHB cycles after the
     * enable bit is written, so a GPIOD write issued straight away can
     * be lost. Workaround: read the RCC register back, then a DSB so
     * every earlier memory access has completed before we go on.
     */
    dummy = RCC->AHB1ENR;
    (void)dummy;
    __DSB();
}

static void pd12_output_init(void)
{
    /* MODER: 2 bits per pin. 01 = general-purpose output. */
    GPIOD->MODER   = (GPIOD->MODER & ~(3UL << (LED_PIN * 2U)))
                   | (1UL << (LED_PIN * 2U));

    /* OTYPER: 1 bit per pin. 0 = push-pull. */
    GPIOD->OTYPER &= ~(1UL << LED_PIN);

    /* OSPEEDR: 2 bits per pin. 00 = low speed (plenty for an LED). */
    GPIOD->OSPEEDR &= ~(3UL << (LED_PIN * 2U));

    /* PUPDR: 2 bits per pin. 00 = no pull-up, no pull-down. */
    GPIOD->PUPDR  &= ~(3UL << (LED_PIN * 2U));

    /* Start with the LED off: BSRR upper half (BRx) resets the pin. */
    GPIOD->BSRR = (1UL << (LED_PIN + 16U));
}

static void delay_ms_busy(uint32_t ms)
{
    /* Loop passes per millisecond at the current core clock. */
    uint32_t iters_per_ms = (SystemCoreClock / 1000U) / LOOP_CYCLES_PER_ITER;
    volatile uint32_t i;

    while (ms-- > 0U) {
        for (i = 0U; i < iters_per_ms; i++) {
            __NOP();
        }
    }
}

int main(void)
{
    /* Real core clock from the RCC registers (16 MHz HSI after reset,
       unless SystemInit() changed it). */
    SystemCoreClockUpdate();

    /* Silicon revision: REV_ID = bits 31:16. Check it against ES0182. */
    g_idcode = DBGMCU->IDCODE;

    gpiod_clock_enable();
    pd12_output_init();

    for (;;) {
        /*
         * Toggle using BSRR, which sets or resets the pin in a single
         * write (no read-modify-write of ODR that an interrupt could
         * corrupt). Low half (BSx) sets the pin, high half (BRx) resets it.
         */
        if ((GPIOD->ODR & (1UL << LED_PIN)) != 0U) {
            GPIOD->BSRR = (1UL << (LED_PIN + 16U));   /* PD12 low  */
        } else {
            GPIOD->BSRR = (1UL << LED_PIN);           /* PD12 high */
        }

        delay_ms_busy(BLINK_HALF_PERIOD_MS);
    }
}
```

## Notes on the code

- **Bit positions are written out with shifts** (`3UL << (12 * 2)`) instead of macros such as `GPIO_MODER_MODER12` or `GPIO_MODER_MODE12`. The name of that macro changed between versions of the CMSIS header, so the shifts compile with any version. `RCC_AHB1ENR_GPIODEN` has the same name in all versions.
- **`BSRR` (bit set/reset register)**: writing 1 to bit *n* sets pin *n*, writing 1 to bit *n+16* resets it, and writing 0 changes nothing. Each change is therefore one store and can't be undone halfway by an interrupt. `GPIOD->ODR ^= (1UL << 12);` would also work in this single-threaded program.
- **`SystemCoreClockUpdate()` and `SystemCoreClock`** are defined in `system_stm32f4xx.c`, which comes with the CMSIS device files. That file is not HAL. If you don't link it, replace `SystemCoreClock` with `16000000U` (HSI after reset) and remove the call.
- **`__DSB()` and `__NOP()`** are CMSIS-Core intrinsics that `stm32f4xx.h` pulls in through `core_cm4.h`. They compile to the single instructions `DSB` and `NOP`.
