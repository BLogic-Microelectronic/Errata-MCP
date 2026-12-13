# nRF52840 (rev 3): timing bursts with TIMER1 at 1 MHz and stopping it between bursts

## What the program does

1. Sets up TIMER1 once. It counts in **timer mode** (it counts clock ticks, not external events), uses a 32-bit counter, and runs at 1 MHz (`PRESCALER = 4`, so f = 16 MHz / 2^4 = 1 MHz and one tick is 1 µs).
2. For each burst it:
   - clears the counter and starts TIMER1,
   - calls `do_work()`,
   - triggers `TASKS_CAPTURE[0]`. This copies the running counter into `CC[0]` (a "capture/compare" register), and the program then reads `CC[0]`,
   - turns the timer off with **`TASKS_STOP` followed by `TASKS_SHUTDOWN`**. The reason is the erratum described below.
3. Sleeps for one second between bursts. It uses RTC0 running from the 32.768 kHz low-frequency clock, and the CPU waits in `WFE` (wait-for-event, a low-power sleep) rather than in a busy loop, so the 16 MHz clock tree can be idle between bursts too.

## The silicon errata this code handles

### Erratum 78: "TIMER: High current consumption when using timer STOP task only"

This is the one that matters most here. On the nRF52840, if you only trigger `TASKS_STOP`, the timer stops counting but keeps its clock request active. The high-frequency clock (HFCLK) therefore stays on, and the chip draws far more current than you'd expect from a stopped timer. Nordic's workaround is to **trigger `TASKS_SHUTDOWN` after `TASKS_STOP`, or instead of it**. As far as I know, this erratum is listed for every nRF52840 revision, including revision 3, so it isn't conditional on the revision here.

Some notes on how the code handles it:
- Newer register headers and product specifications mark `TASKS_SHUTDOWN` as "deprecated". It is still the documented workaround for this erratum, and `nrf52840.h` still defines it at offset `0x010`.
- The program reads `CC[0]` *before* it triggers SHUTDOWN, so the result doesn't depend on what SHUTDOWN does to the timer's internal state.
- Every burst starts with `TASKS_CLEAR` and then `TASKS_START`, so it doesn't matter what state SHUTDOWN left the counter in.

### Erratum 87: "CPU: Unexpected wake from System ON Idle when using FPU"

This affects the one-second sleep. If the FPU (floating-point unit) has raised an exception flag in `FPSCR`, the FPU interrupt stays pending and wakes the CPU out of `WFE` straight away. The CPU then never actually sleeps, which wastes the current you are trying to save. The workaround is to clear the exception bits in `FPSCR`, read `FPSCR` back, and clear the pending `FPU_IRQn` before every `WFE`. The code does this only when the build uses the FPU (`__FPU_USED == 1`).

### Errata handled by the standard startup code

Nordic's `system_nrf52840.c` (`SystemInit()`) applies the general start-up workarounds for the chip, such as the CLOCK register reset erratum (36). This `main.c` assumes you link the standard `gcc_startup_nrf52840.S` and `system_nrf52840.c` from the nRF MDK, as almost every bare-metal nRF52 project does.

> I wrote this without access to the errata document, as you asked. Before you rely on it, check the erratum numbers and revision coverage against Nordic's current *nRF52840 Rev 3 Errata* document.

## Measurement accuracy notes

- **Clock source:** If nothing has started the crystal oscillator, TIMER1 runs from the internal RC oscillator (HFINT). Its frequency tolerance is a few percent, so a "1000 µs" reading might really be 980 or 1020 µs. With `USE_HFXO 1` (the default), the program starts the 32 MHz crystal oscillator (HFXO) right before each burst and releases it right after, so it draws current only while measuring. Crystal start-up takes a few hundred microseconds per burst. It happens *before* the timer starts, so it isn't counted. Set `USE_HFXO 0` if a few percent of error is acceptable and you want the lowest possible energy per burst.
- **Overhead:** The measured interval includes the trigger of the START task, the function call and return, and the trigger of the CAPTURE task. The program measures an empty function once at boot (`g_overhead_us`) and subtracts that from every reading.
- **Resolution:** The result is ±1 tick, which is ±1 µs.
- **Range:** A 32-bit counter at 1 MHz wraps after about 71.6 minutes. That is far longer than any realistic burst.
- **Results:** The values are kept in `volatile` globals (`g_last_burst_us`, `g_raw_ticks`, `g_burst_count`) so you can watch them in a debugger. No UART or RTT is pulled in.

## main.c

```c
/*
 * main.c - nRF52840 (rev 3), bare metal, nrf.h only (no nrfx, no SoftDevice).
 *
 * Measures how long do_work() takes using TIMER1 at 1 MHz (1 tick = 1 us).
 * Between bursts, TIMER1 is fully powered down and the CPU sleeps for one
 * second on RTC0.
 *
 * Silicon errata handled:
 *   - nRF52840 Erratum 78: TIMER keeps its HFCLK request (high current) when
 *     only TASKS_STOP is used -> trigger TASKS_SHUTDOWN after TASKS_STOP.
 *   - nRF52840 Erratum 87: FPU interrupt causes unexpected wake from WFE ->
 *     clear FPSCR exception flags and the pending FPU IRQ before sleeping.
 *   - Start-up errata are handled by SystemInit() in system_nrf52840.c (MDK).
 */

#include <stdint.h>
#include <stdbool.h>
#include "nrf.h"

/* 1: run the timer from the 32 MHz crystal (accurate, costs HFXO start-up
 *    current per burst).
 * 0: run from the internal HFINT RC oscillator (a few % tolerance, lowest
 *    energy). */
#ifndef USE_HFXO
#define USE_HFXO 1
#endif

#define TIMER_PRESCALER_1MHZ   4u        /* 16 MHz / 2^4 = 1 MHz            */
#define RTC_TICKS_PER_SECOND   32768u    /* RTC0 PRESCALER = 0 -> 32.768 kHz */
#define RTC_COUNTER_MASK       0x00FFFFFFu /* RTC counter is 24 bits wide   */

/* Results, visible in a debugger. */
volatile uint32_t g_raw_ticks;      /* raw TIMER1 count of the last burst      */
volatile uint32_t g_overhead_us;    /* measured cost of an empty call          */
volatile uint32_t g_last_burst_us;  /* last burst duration, overhead removed  */
volatile uint32_t g_burst_count;

/* ------------------------------------------------------------------------- */
/* Work being measured. Replace this (or define do_work() elsewhere; this    */
/* default is weak, so your strong definition wins at link time).            */
/* ------------------------------------------------------------------------- */
__attribute__((weak)) void do_work(void)
{
    for (volatile uint32_t i = 0; i < 10000u; i++) {
        /* placeholder load */
    }
}

/* Empty function used to measure the fixed overhead of a measurement. */
__attribute__((noinline)) static void empty_work(void)
{
    __asm volatile ("" ::: "memory");
}

/* ------------------------------------------------------------------------- */
/* Clocks                                                                    */
/* ------------------------------------------------------------------------- */
static void lfclk_start(void)
{
    /* LFRC needs no external crystal. Use CLOCK_LFCLKSRC_SRC_Xtal instead
     * if your board has a 32.768 kHz crystal (more accurate, lower current). */
    NRF_CLOCK->LFCLKSRC = (CLOCK_LFCLKSRC_SRC_RC << CLOCK_LFCLKSRC_SRC_Pos);

    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_LFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_LFCLKSTARTED == 0) {
        /* wait */
    }
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
}

#if USE_HFXO
static void hfxo_start(void)
{
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_HFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_HFCLKSTARTED == 0) {
        /* wait for crystal to stabilise */
    }
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
}

static void hfxo_stop(void)
{
    /* Releases the crystal; HFCLK falls back to HFINT only while something
     * (CPU, a running peripheral) still requests it. */
    NRF_CLOCK->TASKS_HFCLKSTOP = 1;
}
#endif

/* ------------------------------------------------------------------------- */
/* TIMER1                                                                    */
/* ------------------------------------------------------------------------- */

/* Fully turn TIMER1 off.
 * Erratum 78: TASKS_STOP alone leaves the timer's clock request active and
 * the current stays high. TASKS_SHUTDOWN after TASKS_STOP releases it. */
static inline void timer1_power_down(void)
{
    NRF_TIMER1->TASKS_STOP = 1;
    NRF_TIMER1->TASKS_SHUTDOWN = 1;
}

static void timer1_init(void)
{
    timer1_power_down();                  /* known state, configure while off */

    NRF_TIMER1->INTENCLR = 0xFFFFFFFFu;   /* no interrupts                    */
    NRF_TIMER1->SHORTS   = 0;             /* no automatic task shortcuts      */
    NRF_TIMER1->MODE     = (TIMER_MODE_MODE_Timer << TIMER_MODE_MODE_Pos);
    NRF_TIMER1->BITMODE  = (TIMER_BITMODE_BITMODE_32Bit << TIMER_BITMODE_BITMODE_Pos);
    NRF_TIMER1->PRESCALER = TIMER_PRESCALER_1MHZ;

    for (uint32_t i = 0; i < 4u; i++) {   /* TIMER1 has CC[0..3]               */
        NRF_TIMER1->EVENTS_COMPARE[i] = 0;
        NRF_TIMER1->CC[i] = 0;
    }
}

/* Returns the number of 1 us ticks spent in fn(), including fixed overhead. */
static uint32_t timer1_measure(void (*fn)(void))
{
    uint32_t ticks;

    NRF_TIMER1->TASKS_CLEAR = 1;          /* counter = 0                      */
    NRF_TIMER1->TASKS_START = 1;

    fn();

    NRF_TIMER1->TASKS_CAPTURE[0] = 1;     /* copy running counter to CC[0]    */
    ticks = NRF_TIMER1->CC[0];            /* read before shutting down        */

    timer1_power_down();                  /* STOP + SHUTDOWN (erratum 78)     */

    return ticks;
}

/* ------------------------------------------------------------------------- */
/* RTC0 one-second sleep                                                     */
/* ------------------------------------------------------------------------- */
static void rtc0_init(void)
{
    NRF_RTC0->TASKS_STOP = 1;
    NRF_RTC0->PRESCALER  = 0;             /* 32.768 kHz tick                  */
    NRF_RTC0->EVENTS_COMPARE[0] = 0;

    /* The interrupt is enabled in the RTC but NOT in the NVIC. With
     * SEVONPEND set, the RTC IRQ becoming pending generates a wake-up event
     * for WFE without any handler running. */
    NRF_RTC0->INTENSET = RTC_INTENSET_COMPARE0_Msk;
    NVIC_DisableIRQ(RTC0_IRQn);
    NVIC_ClearPendingIRQ(RTC0_IRQn);
    SCB->SCR |= SCB_SCR_SEVONPEND_Msk;

    NRF_RTC0->TASKS_CLEAR = 1;
    NRF_RTC0->TASKS_START = 1;
}

static inline void cpu_sleep(void)
{
#if defined(__FPU_USED) && (__FPU_USED == 1)
    /* Erratum 87: a set FPU exception flag keeps the FPU IRQ pending and
     * wakes the CPU from WFE at once. Clear the cumulative exception flags
     * (IOC, DZC, OFC, UFC, IXC, IDC), read back, clear the pending IRQ. */
    __set_FPSCR(__get_FPSCR() & ~(0x0000009Fu));
    (void)__get_FPSCR();
    NVIC_ClearPendingIRQ(FPU_IRQn);
#endif
    __WFE();
}

static void delay_1s(void)
{
    NRF_RTC0->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC0->EVENTS_COMPARE[0];    /* read back: make sure clear landed */
    NVIC_ClearPendingIRQ(RTC0_IRQn);

    NRF_RTC0->CC[0] = (NRF_RTC0->COUNTER + RTC_TICKS_PER_SECOND) & RTC_COUNTER_MASK;

    /* Loop because WFE can also return on unrelated or stale events. */
    while (NRF_RTC0->EVENTS_COMPARE[0] == 0) {
        cpu_sleep();
    }

    NRF_RTC0->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC0->EVENTS_COMPARE[0];
    NVIC_ClearPendingIRQ(RTC0_IRQn);
}

/* ------------------------------------------------------------------------- */
/* main                                                                      */
/* ------------------------------------------------------------------------- */
static uint32_t measure_burst(void (*fn)(void))
{
    uint32_t ticks;
#if USE_HFXO
    hfxo_start();                         /* accurate 1 MHz for this burst    */
#endif
    ticks = timer1_measure(fn);
#if USE_HFXO
    hfxo_stop();                          /* release crystal between bursts   */
#endif
    return ticks;
}

int main(void)
{
    lfclk_start();
    rtc0_init();
    timer1_init();

    /* Calibrate fixed overhead (task triggers + call/return) once. */
    g_overhead_us = measure_burst(empty_work);

    for (;;) {
        uint32_t ticks = measure_burst(do_work);

        g_raw_ticks     = ticks;
        g_last_burst_us = (ticks > g_overhead_us) ? (ticks - g_overhead_us) : 0u;
        g_burst_count++;

        /* TIMER1 is STOPped + SHUT DOWN here; HFXO released; CPU sleeps. */
        delay_1s();
    }
}
```

## Summary of the key point

At the end of every burst, use

```c
NRF_TIMER1->TASKS_STOP = 1;
NRF_TIMER1->TASKS_SHUTDOWN = 1;   /* nRF52840 erratum 78 workaround */
```

and not `TASKS_STOP` alone. With STOP alone, the timer looks stopped, but on the nRF52840 (rev 3 included) it keeps HFCLK requested, and the device never reaches its low idle current between bursts. Read `CC[0]` before the shutdown, and `TASKS_CLEAR` + `TASKS_START` the timer again at the start of each burst.
