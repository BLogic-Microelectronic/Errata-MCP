# nRF52840 (rev 3): timing bursts with TIMER1 at 1 MHz, low power between bursts

## What the program does

1. TIMER1 is set up once as a 32-bit timer that counts at 1 MHz, so one tick is 1 µs. A 32-bit counter at 1 MHz only wraps after about 71 minutes, so a burst cannot overflow it.
2. For each burst:
   - `TASKS_CLEAR` sets the counter to 0, then `TASKS_START` starts it.
   - `do_work()` runs.
   - `TASKS_CAPTURE[0]` copies the running counter into `CC[0]`, and the program reads `CC[0]`. That value is the burst time in microseconds.
   - The timer is then stopped in the way the errata asks for (see below).
3. The program waits one second in a low-power sleep. The CPU sleeps with `WFE` and RTC2 wakes it. RTC2 runs from the 32.768 kHz low-frequency clock, so no high-frequency clock has to stay on during the wait.

Some terms used below:
- A **task** is a register you write `1` to in order to make a peripheral do something, for example `TASKS_START`.
- An **event** is a register the peripheral sets to `1` when something happens, for example `EVENTS_COMPARE[0]`.
- **PCLK1M** is the internal 1 MHz peripheral clock. With `PRESCALER = 4` (16 MHz / 2^4 = 1 MHz) the TIMER runs from PCLK1M. That draws less current than the 16 MHz clock path.
- **HFINT** is the internal 64 MHz RC oscillator. **HFXO** is the external 32 MHz crystal. A running TIMER asks for an HF clock, and HFINT is used unless your code starts HFXO.

## Errata taken into account

### Anomaly 78: "TIMER: High current consumption when using timer STOP task only"
This one matters most for this task. On the nRF52840, rev 3 included, a TIMER that was stopped with `TASKS_STOP` alone can keep requesting its clock. The chip then keeps drawing roughly the current of a running timer (hundreds of µA) between bursts, which defeats the point of stopping it.

The documented workaround is to trigger `TASKS_SHUTDOWN` after (or instead of) `TASKS_STOP`. Current product specifications mark `TASKS_SHUTDOWN` as deprecated, but it is still in `nrf52840.h` at offset 0x010, and it is the task that releases the clock request. The order in the code is:

```c
NRF_TIMER1->TASKS_CAPTURE[0] = 1;   /* latch the count first            */
elapsed = NRF_TIMER1->CC[0];        /* read it before any stop/shutdown */
NRF_TIMER1->TASKS_STOP     = 1;
NRF_TIMER1->TASKS_SHUTDOWN = 1;     /* errata 78 workaround             */
```

The capture and read come before STOP and SHUTDOWN, so the shutdown cannot touch the measured value. The next burst does CLEAR and then START again, so starting after a SHUTDOWN works normally. If a later revision does not have the anomaly, the extra SHUTDOWN write does no harm.

### Anomaly 87: "CPU: Unexpected wake from System ON Idle when using FPU"
If `do_work()` uses floating point, an FPU exception flag (for example inexact) can stay set in `FPSCR`. That keeps the FPU interrupt pending, so `WFE` returns at once and the CPU busy-loops instead of sleeping. The workaround is to clear the exception bits in `FPSCR`, read `FPSCR` back so the write completes, and clear the pending `FPU_IRQn` before each `WFE`. The code does this whenever the build uses the FPU (`__FPU_USED == 1`).

### Startup errata
Several nRF52840 anomalies are worked around at reset by `SystemInit()` in the MDK's `system_nrf52840.c`, which the MDK startup file calls before `main()`. Build with the stock MDK `gcc_startup_nrf52840.S` and `system_nrf52840.c` and do not replace `SystemInit()`. This program does not repeat those workarounds.

## Notes on accuracy

With nothing else running, the TIMER gets its clock from HFINT, which is accurate only to the percent level. If you need µs-level accuracy over long bursts, define `MEASURE_WITH_HFXO` to `1`. The code then starts the crystal before each burst and stops it afterwards. That costs the crystal's startup time (a few hundred µs, spent before the timer starts, so it is not counted) and some current during the burst. Between bursts the crystal is off either way.

The one-second delay starts after `do_work()` returns, so the loop period is 1 s plus the burst time. If you need a fixed 1 s period, add 32768 to the previous compare value instead of to the current `COUNTER`.

## main.c

```c
/*
 * nRF52840 (rev 3), bare metal, nrf.h register access only.
 * TIMER1 @ 1 MHz measures the duration of do_work().
 * Between bursts the timer is fully stopped (errata 78 workaround) and the
 * CPU sleeps for ~1 s using RTC2 on the 32.768 kHz LFCLK.
 */

#include <stdint.h>
#include <stdbool.h>
#include "nrf.h"

/* Set to 1 to run the timer from the 32 MHz crystal during each burst
 * (more accurate, more current during the burst). */
#ifndef MEASURE_WITH_HFXO
#define MEASURE_WITH_HFXO 0
#endif

#define RTC_TICKS_PER_SECOND  32768UL     /* RTC2 PRESCALER = 0           */
#define RTC_COUNTER_MASK      0x00FFFFFFUL /* RTC counter is 24 bits wide  */

/* Most recent burst duration in microseconds. volatile so a debugger
 * can watch it and the compiler keeps the store. */
volatile uint32_t g_last_burst_us;

/* The work being timed. Provide your own do_work() in another file; this
 * weak stub is only used when you don't. */
__attribute__((weak)) void do_work(void)
{
    for (volatile uint32_t i = 0; i < 10000; i++) {
        __NOP();
    }
}

/* ------------------------------------------------------------------ */
/* Clocks                                                              */
/* ------------------------------------------------------------------ */

static void lfclk_start(void)
{
    /* Internal 32.768 kHz RC oscillator. Use CLOCK_LFCLKSRC_SRC_Xtal
     * instead if your board has a 32.768 kHz crystal. */
    NRF_CLOCK->LFCLKSRC = (CLOCK_LFCLKSRC_SRC_RC << CLOCK_LFCLKSRC_SRC_Pos);

    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_LFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_LFCLKSTARTED == 0) {
        /* wait */
    }
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
}

#if MEASURE_WITH_HFXO
static void hfxo_start(void)
{
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_HFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_HFCLKSTARTED == 0) {
        /* wait */
    }
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
}

static void hfxo_stop(void)
{
    NRF_CLOCK->TASKS_HFCLKSTOP = 1;
}
#endif

/* ------------------------------------------------------------------ */
/* TIMER1: 1 MHz, 32-bit                                               */
/* ------------------------------------------------------------------ */

static void timer1_init(void)
{
    /* Make sure it is not running before changing MODE/BITMODE/PRESCALER. */
    NRF_TIMER1->TASKS_STOP     = 1;
    NRF_TIMER1->TASKS_SHUTDOWN = 1;   /* errata 78: release clock request */

    NRF_TIMER1->MODE      = TIMER_MODE_MODE_Timer << TIMER_MODE_MODE_Pos;
    NRF_TIMER1->BITMODE   = TIMER_BITMODE_BITMODE_32Bit << TIMER_BITMODE_BITMODE_Pos;
    NRF_TIMER1->PRESCALER = 4;        /* 16 MHz / 2^4 = 1 MHz -> 1 tick = 1 us */

    NRF_TIMER1->SHORTS   = 0;         /* no shortcuts                     */
    NRF_TIMER1->INTENCLR = 0xFFFFFFFFUL; /* no interrupts                 */
    NRF_TIMER1->EVENTS_COMPARE[0] = 0;

    NRF_TIMER1->TASKS_CLEAR = 1;
}

static inline void timer1_start_from_zero(void)
{
    NRF_TIMER1->TASKS_CLEAR = 1;      /* counter = 0                      */
    NRF_TIMER1->TASKS_START = 1;
}

static inline uint32_t timer1_capture_and_stop(void)
{
    /* Capture first, read CC[0], and only then stop/shut down. */
    NRF_TIMER1->TASKS_CAPTURE[0] = 1;
    uint32_t ticks = NRF_TIMER1->CC[0];

    /* Errata 78 (nRF52840 incl. rev 3): STOP alone can leave the timer
     * drawing running-level current. SHUTDOWN after STOP fixes it. */
    NRF_TIMER1->TASKS_STOP     = 1;
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    return ticks;
}

/* ------------------------------------------------------------------ */
/* RTC2-based ~1 s low-power delay                                     */
/* ------------------------------------------------------------------ */

static void rtc2_init(void)
{
    NRF_RTC2->TASKS_STOP = 1;
    NRF_RTC2->PRESCALER  = 0;                 /* 32768 Hz tick              */
    NRF_RTC2->EVTENCLR   = 0xFFFFFFFFUL;
    NRF_RTC2->INTENCLR   = 0xFFFFFFFFUL;
    NRF_RTC2->EVENTS_COMPARE[0] = 0;

    /* Let COMPARE0 set the RTC2 interrupt pending, but keep the IRQ
     * disabled in the NVIC. With SEVONPEND set, a newly pending interrupt
     * wakes WFE without running any handler. */
    NRF_RTC2->INTENSET = RTC_INTENSET_COMPARE0_Msk;
    NVIC_DisableIRQ(RTC2_IRQn);
    NVIC_ClearPendingIRQ(RTC2_IRQn);
    SCB->SCR |= SCB_SCR_SEVONPEND_Msk;

    NRF_RTC2->TASKS_CLEAR = 1;
    NRF_RTC2->TASKS_START = 1;
}

static inline void fpu_errata_87_workaround(void)
{
#if defined(__FPU_USED) && (__FPU_USED == 1)
    /* Errata 87: clear the FPU exception flags (IOC, DZC, OFC, UFC, IXC, IDC)
     * and the pending FPU interrupt, otherwise WFE returns immediately. */
    __set_FPSCR(__get_FPSCR() & ~(0x0000009FUL));
    (void)__get_FPSCR();              /* make sure the write has completed */
    NVIC_ClearPendingIRQ(FPU_IRQn);
#endif
}

static void delay_1s_low_power(void)
{
    NRF_RTC2->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC2->EVENTS_COMPARE[0];        /* flush the write            */
    NVIC_ClearPendingIRQ(RTC2_IRQn);

    NRF_RTC2->CC[0] = (NRF_RTC2->COUNTER + RTC_TICKS_PER_SECOND) & RTC_COUNTER_MASK;

    while (NRF_RTC2->EVENTS_COMPARE[0] == 0) {
        fpu_errata_87_workaround();
        /* If the compare fired between the check and here, the pending IRQ
         * has already set the event register and WFE returns at once, so
         * no wake-up is lost. Other wake-ups just re-run the check. */
        __WFE();
    }

    NRF_RTC2->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC2->EVENTS_COMPARE[0];
    NVIC_ClearPendingIRQ(RTC2_IRQn);
}

/* ------------------------------------------------------------------ */

int main(void)
{
    /* SystemInit() (MDK system_nrf52840.c) has already applied the
     * startup-time errata workarounds before main() runs. */

    lfclk_start();
    rtc2_init();
    timer1_init();

    /* Clear the CPU event register once so the first WFE really sleeps. */
    __SEV();
    __WFE();

    for (;;) {
#if MEASURE_WITH_HFXO
        hfxo_start();                 /* startup time not included below  */
#endif
        timer1_start_from_zero();
        do_work();
        g_last_burst_us = timer1_capture_and_stop();
#if MEASURE_WITH_HFXO
        hfxo_stop();
#endif

        /* Use g_last_burst_us here (log it, store it, etc.). */

        delay_1s_low_power();
    }
}
```

## Summary

- TIMER1: `MODE = Timer`, `BITMODE = 32Bit`, `PRESCALER = 4`, giving 1 µs per tick from PCLK1M.
- Per burst: `CLEAR`, `START`, `do_work()`, `CAPTURE[0]`, read `CC[0]`, then `STOP` followed by `SHUTDOWN`. The `SHUTDOWN` is the errata 78 workaround, without which the "stopped" timer keeps drawing current on the nRF52840 rev 3.
- Between bursts the CPU sleeps with `WFE`, woken by RTC2 on the LFCLK. FPU flags are cleared first (errata 87) so the sleep is not cut short when `do_work()` uses floating point.
- Startup errata are handled by the MDK's `SystemInit()`, so keep the stock startup files.
