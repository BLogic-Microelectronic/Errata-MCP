# STM32F407VG: blink PD12 with registers only (CMSIS header, no HAL/LL)

PD12 is the green LED on the STM32F4-Discovery board. The program below:

1. enables the GPIOD clock in RCC (RCC = Reset and Clock Control, the block that switches each peripheral's clock on or off),
2. handles the RCC clock-enable erratum (explained below),
3. sets PD12 as a push-pull output (push-pull means the pin actively drives both high and low, as opposed to open-drain, which can only pull low),
4. toggles PD12 about every 500 ms from a busy-wait loop in `main`.

## The erratum that applies here

**ES0182 (STM32F40x/41x errata sheet), "Delay after an RCC peripheral clock enabling".**

> After setting a peripheral's clock-enable bit in RCC, the peripheral is not clocked straight away. The first access to its registers must wait **2 AHB clock cycles** for an AHB peripheral (GPIO ports are on AHB1), or **1 + (AHB/APB prescaler ratio)** cycles for an APB peripheral. An access made earlier can be lost: the write simply does not happen.

Why this matters for this program: with optimisation turned on, the compiler can place the write to `GPIOD->MODER` directly after the write to `RCC->AHB1ENR`. The `MODER` write can then reach GPIOD before its clock runs and be dropped. PD12 stays an input and the LED never lights, and the bug comes and goes with the optimisation level.

ST's documented workarounds, both used below:

- **Dummy read-back** of the RCC register you just wrote. The read cannot finish until the write has gone through the bus, and that takes the needed cycles. ST's own HAL macro `__HAL_RCC_GPIOD_CLK_ENABLE()` does exactly this.
- **`__DSB()`** (Data Synchronization Barrier, a Cortex-M4 instruction): the CPU does not run the next instruction until every memory access before it has completed.

Because `RCC` is declared through `volatile` pointers in the CMSIS header, the compiler will not remove the `(void)RCC->AHB1ENR;` read.

### About "silicon revision 6"

I couldn't confirm a revision named "6" for the STM32F40x. The revision codes I remember from ES0182 are letters and digits such as A, Z, Y, 1 and 2. You can read the chip's real revision from `DBGMCU->IDCODE`: the upper 16 bits (`REV_ID`) give the revision code, and the lower 12 bits (`DEV_ID`) should be `0x413` for the F405/407/415/417. Check that code against the **current** ES0182 to see which errata list applies to your part. As far as I remember, the RCC clock-enable delay is not limited to one revision. The workaround costs a few cycles and is safe on every revision, so the code always applies it.

As far as I know, the other errata in ES0182 (for example I2C, FSMC, USB OTG, flash prefetch on early revisions, and debug in low-power modes) do not affect a program that uses only RCC, GPIO and SysTick.

## Timing approach

After reset, the chip runs from the internal 16 MHz RC oscillator (HSI), as long as `SystemInit()` in your startup code does not set up the PLL. A plain `for` loop with a counter is a poor clock: its speed changes with the optimisation level and with flash wait states. Here SysTick does the timing. SysTick is the Cortex-M4's built-in 24-bit down-counter. It is **polled**, with no interrupt, so `main` still busy-waits, but each 1 ms tick is exact:

- `SysTick->LOAD = 16000 - 1` → the counter wraps every 16 000 CPU cycles = 1 ms at 16 MHz.
- The `COUNTFLAG` bit in `SysTick->CTRL` is set on each wrap and cleared when `CTRL` is read, so the code waits until it reads 1.

If your `SystemInit()` raises the clock (for example to 168 MHz), the code uses `SystemCoreClock`, which `SystemInit()`/`SystemCoreClockUpdate()` keep up to date, so the delay stays correct.

The pin is toggled through **BSRR** (Bit Set/Reset Register): writing bit 12 sets PD12, and writing bit 12+16 = 28 clears it. Each write is one atomic store, with no read-modify-write of `ODR`.

## main.c

```c
/*
 * main.c - STM32F407VG, bare-metal, CMSIS device header only.
 * Blinks PD12 (green LED on STM32F4-Discovery), about 500 ms per toggle.
 *
 * Build define required by stm32f4xx.h:  -DSTM32F407xx
 * Startup file / SystemInit() / SystemCoreClock come from the CMSIS
 * device package (startup_stm32f407xx.s + system_stm32f4xx.c).
 */
#include <stdint.h>
#include "stm32f4xx.h"

#define LED_PIN      12U

/* ---------------------------------------------------------------------
 * 1 ms busy-wait based on SysTick polling (no interrupt is used).
 * ------------------------------------------------------------------- */
static void systick_init_1ms(void)
{
    SysTick->CTRL = 0U;                              /* stop SysTick while configuring */
    SysTick->LOAD = (SystemCoreClock / 1000U) - 1U;  /* reload: 1 ms worth of CPU cycles */
    SysTick->VAL  = 0U;                              /* any write clears the counter and COUNTFLAG */
    SysTick->CTRL = SysTick_CTRL_CLKSOURCE_Msk       /* clock = processor clock (HCLK) */
                  | SysTick_CTRL_ENABLE_Msk;         /* start counting; TICKINT left 0 = no IRQ */
}

static void delay_ms(uint32_t ms)
{
    while (ms-- > 0U) {
        /* COUNTFLAG goes to 1 when the counter wraps from 1 to 0;
           reading CTRL clears it again. */
        while ((SysTick->CTRL & SysTick_CTRL_COUNTFLAG_Msk) == 0U) {
            /* busy wait */
        }
    }
}

int main(void)
{
    /* Keep SystemCoreClock correct in case the startup changed the clocks. */
    SystemCoreClockUpdate();

    /* --- 1. Enable the GPIOD clock (GPIOD sits on the AHB1 bus) ------ */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;

    /* --- 2. Erratum ES0182 "Delay after an RCC peripheral clock enabling"
     * The GPIOD registers must not be accessed before 2 AHB cycles have
     * passed since the clock was enabled. Workaround as recommended by ST:
     * read the RCC register back (the read waits for the write to finish),
     * then a DSB so nothing that follows can be issued early.            */
    (void)RCC->AHB1ENR;   /* volatile read: the compiler cannot remove it */
    __DSB();

    /* --- 3. PD12 = general-purpose push-pull output ------------------ */
    /* MODER: 2 bits per pin, 01 = general-purpose output */
    GPIOD->MODER   &= ~(3UL << (LED_PIN * 2U));
    GPIOD->MODER   |=  (1UL << (LED_PIN * 2U));

    /* OTYPER: 1 bit per pin, 0 = push-pull */
    GPIOD->OTYPER  &= ~(1UL << LED_PIN);

    /* OSPEEDR: 2 bits per pin, 00 = low speed (enough for an LED, less EMI) */
    GPIOD->OSPEEDR &= ~(3UL << (LED_PIN * 2U));

    /* PUPDR: 2 bits per pin, 00 = no pull-up / pull-down */
    GPIOD->PUPDR   &= ~(3UL << (LED_PIN * 2U));

    /* Start with the LED off: BSRR upper half (bit 12+16) resets the pin */
    GPIOD->BSRR = (1UL << (LED_PIN + 16U));

    /* --- 4. Timing source for the busy loop -------------------------- */
    systick_init_1ms();

    /* --- 5. Toggle about every 500 ms -------------------------------- */
    for (;;) {
        if ((GPIOD->ODR & (1UL << LED_PIN)) != 0U) {
            GPIOD->BSRR = (1UL << (LED_PIN + 16U));  /* currently high -> drive low */
        } else {
            GPIOD->BSRR = (1UL << LED_PIN);          /* currently low  -> drive high */
        }
        delay_ms(500U);
    }
}
```

## Notes

- **Required define:** the CMSIS header picks the device from a macro, so build with `-DSTM32F407xx`. Without it, `stm32f4xx.h` stops with an `#error`.
- **Startup code:** `startup_stm32f407xx.s` calls `SystemInit()` before `main`. In the stock `system_stm32f4xx.c`, `SystemInit()` leaves the CPU on the 16 MHz HSI and `SystemCoreClock = 16000000`. The delay adapts if you change that.
- **Why the toggle uses BSRR instead of `ODR ^= ...`:** `ODR ^=` is a read-modify-write of the whole port. If an interrupt changes another PD pin between the read and the write, that change is lost. BSRR touches only the bits you write 1 to. This is general good practice, not an erratum.
- **If you prefer a pure counter loop** (`for (volatile uint32_t i = 0; i < N; i++);`), you must tune `N` by measuring, and it changes with `-O` level and flash wait states. The SysTick-polled version avoids that and is still a busy loop.
- The erratum workaround should go right after **every** RCC clock enable in your projects, not only here. ST's HAL hides it inside each `__HAL_RCC_xxx_CLK_ENABLE()` macro, so it gets forgotten in register-level code.
