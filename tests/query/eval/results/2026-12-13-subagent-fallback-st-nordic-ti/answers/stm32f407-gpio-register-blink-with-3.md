# STM32F407VG (rev 6): bare-metal PD12 blink, register level, errata-aware

## What the errata lookup found

I looked up ES0182 (STM32F405/407xx and STM32F415/417xx device errata, rev 19, 2026-07-17) for the STM32F407VG at silicon revision 6, for the GPIO peripheral and for the RCC clock enable this program uses.

**The one erratum that applies to this program**

- `st-stm32f4-clock-delay-after-clock-enable`: "Peripheral registers not usable right after enabling its RCC clock" (ES0182 rev 19, section 2.2.13). It affects every revision, 6 included, and is not fixed in any revision.
  - The problem, as the errata puts it: *"After a peripheral clock is enabled in RCC, the peripheral becomes active only a few bus cycles later, so an immediate register access may be lost."*
  - It applies here because the code sets `RCC_AHB1ENR_GPIODEN` and then writes `GPIOD->MODER` straight away. Without a delay, that first `MODER` write can be lost. PD12 would then stay an input and the LED would never light, even though the code looks correct.
  - The documented workarounds are *"Execute a DSB after the RCC enable write"*, or *"insert NOPs: 2 for an AHB peripheral"*, or *"do a dummy read of a register of that peripheral right after enabling the clock."*
  - I used `__DSB()`, the CMSIS intrinsic for the Cortex-M4 *Data Synchronization Barrier* instruction. A DSB makes the core wait until every earlier memory access, including the RCC write, has completed before it runs the next instruction. I also added a read-back of `RCC->AHB1ENR`. It is cheap and it makes sure the enable write has reached RCC before the barrier.

**Errata that came up but do not apply to this program**

- `st-stm32f4-dma-dma2-concurrent-ahb-apb2-corruption` (ES0182 section 2.2.19): DMA2 writes to GPIO registers can be repeated or corrupted. It does not apply because this program writes the GPIO registers from the CPU and uses no DMA.
- `st-stm32f4-exti-exti-ph10-pi10` (ES0182 section 2.2.10): selecting PH10 or PI10 for EXTI10 actually routes PH2 or PI2. It does not apply because no EXTI (external interrupt) is used and the program only touches port D.

The lookup tool also notes that revision 6 reports the same REV_ID in `DBGMCU->IDCODE` as revision 5. Only the package marking tells them apart. The workaround above covers all revisions, so the code does not need to detect the revision.

## Design notes (terms explained)

- **Clock after reset.** With no clock setup code, the STM32F407 runs from the **HSI**, its internal 16 MHz RC oscillator. The core (HCLK) then also runs at 16 MHz. At that speed the Flash needs 0 wait states, which is the reset default, so nothing has to be configured.
- **GPIOD is on AHB1.** GPIO ports sit on the AHB1 bus (*Advanced High-performance Bus*). Their clock gates are in `RCC->AHB1ENR`. Port D's bit is `RCC_AHB1ENR_GPIODEN`.
- **The four registers that make PD12 a push-pull output.** Pin 12 uses bits 25:24 in the 2-bit-per-pin registers and bit 12 in the 1-bit-per-pin register.
  - `MODER` (mode): `01` means general-purpose output.
  - `OTYPER` (output type): `0` means push-pull. In push-pull, the pin actively drives both high and low. The other choice is open-drain, which only pulls low.
  - `OSPEEDR` (slew-rate speed): `00` is low speed, which is plenty for an LED and gives the least noise.
  - `PUPDR` (pull-up/pull-down): `00` means no internal pull resistor, which an output does not need.
- **Toggling.** `BSRR` (bit set/reset register) sets or clears pins in a single write. Writing to bit 12 sets PD12, and writing to bit 28 (12 + 16) clears it. Because it is one write and not a read-modify-write of `ODR`, no other pin on port D can be disturbed. The code reads `ODR` (output data register) to find the current level and then writes the opposite one through `BSRR`.
- **The busy-wait delay.** The loop counter is `volatile`. That keeps the compiler from deleting the "useless" loop or folding it into a constant. Each iteration loads, increments, stores, compares and branches, which takes about 8 cycles at 16 MHz. So 16,000,000 × 0.5 s / 8 ≈ 1,000,000 iterations gives about 500 ms. This is approximate: the cycle count per iteration depends on the compiler and the optimization level. Adjust `DELAY_LOOPS` if your measured period differs.
- On the STM32F4-Discovery board, PD12 drives the green LED (LD4). On another board, PD12 simply toggles.

## main.c

```c
/*
 * main.c - STM32F407VG (silicon rev 6), bare metal, CMSIS device header only.
 *
 * Enables the GPIOD clock, configures PD12 as a push-pull output and
 * toggles it about every 500 ms using a busy-wait loop.
 *
 * Clock: reset default, HSI 16 MHz -> HCLK 16 MHz, Flash 0 wait states.
 */

#include <stdint.h>
#include "stm32f4xx.h"   /* define STM32F407xx in the build, e.g. -DSTM32F407xx */

#define LED_PIN          12U

/* HSI = 16 MHz after reset. About 8 cycles per iteration of the volatile
 * loop below gives 16e6 * 0.5 / 8 = 1,000,000 iterations for ~500 ms.
 * The exact figure depends on compiler and optimisation level. */
#define HCLK_HZ          16000000UL
#define CYCLES_PER_LOOP  8UL
#define DELAY_LOOPS      ((HCLK_HZ / 2UL) / CYCLES_PER_LOOP)   /* ~500 ms */

static void delay_busy(uint32_t loops)
{
    /* volatile stops the compiler from removing or collapsing the loop */
    for (volatile uint32_t i = 0U; i < loops; i++) {
        /* busy wait */
    }
}

static void gpiod_pd12_init(void)
{
    /* 1. Enable the GPIOD clock on AHB1. */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;

    /* Workaround for st-stm32f4-clock-delay-after-clock-enable
     * (ES0182 rev 19, section 2.2.13): the peripheral only becomes active a
     * few bus cycles after its RCC clock is enabled, so an immediate register
     * access can be lost. Read the enable register back so the write has
     * reached RCC, then execute a DSB before touching GPIOD. */
    (void)RCC->AHB1ENR;
    __DSB();

    /* 2. PD12 mode = 01 (general-purpose output). */
    GPIOD->MODER &= ~(3UL << (LED_PIN * 2U));
    GPIOD->MODER |=  (1UL << (LED_PIN * 2U));

    /* 3. Output type = 0 (push-pull). */
    GPIOD->OTYPER &= ~(1UL << LED_PIN);

    /* 4. Output speed = 00 (low speed, enough for an LED). */
    GPIOD->OSPEEDR &= ~(3UL << (LED_PIN * 2U));

    /* 5. No pull-up / pull-down. */
    GPIOD->PUPDR &= ~(3UL << (LED_PIN * 2U));

    /* Start with the LED off: BSRR upper half resets the pin. */
    GPIOD->BSRR = (1UL << (LED_PIN + 16U));
}

int main(void)
{
    gpiod_pd12_init();

    for (;;) {
        /* Toggle PD12 with a single atomic BSRR write:
         * bit n sets the pin, bit n+16 resets it. */
        if (GPIOD->ODR & (1UL << LED_PIN)) {
            GPIOD->BSRR = (1UL << (LED_PIN + 16U));   /* currently high -> low */
        } else {
            GPIOD->BSRR = (1UL << LED_PIN);           /* currently low -> high */
        }

        delay_busy(DELAY_LOOPS);                      /* ~500 ms */
    }
}
```

### Build notes

- Compile with the device macro so `stm32f4xx.h` picks the F407 definitions. For example: `arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -DSTM32F407xx -I<CMSIS/Include> -I<CMSIS/Device/ST/STM32F4xx/Include> ...`.
- You still need a startup file (vector table and `Reset_Handler`) and a linker script for the STM32F407VG. Those are not HAL or LL code. If your startup file calls `SystemInit()`, link the CMSIS `system_stm32f4xx.c` or provide an empty `SystemInit()`. The CMSIS `SystemInit()` leaves the chip on HSI 16 MHz by default, so the timing above still holds.
- If you later raise the clock (for example PLL to 168 MHz), scale `HCLK_HZ` to match. Also set the Flash wait states first.
