# nRF52840 (rev 3): timing work bursts with TIMER1 at 1 MHz, low current between bursts

## Errata that apply

I looked up the nRF52840 revision 3 errata for the TIMER peripheral. One erratum matters for this code:

- **nordic-nrf52-timer-stop-only-high-current**, "Stopping a TIMER with STOP alone leaves current consumption high" (Nordic Anomaly 78, nRF52840-Rev3-Errata v1.4, 2026-05-11). It affects revisions 1, 2 and 3 and is not fixed.
  - Trigger: the timer "was started with START" and "is then stopped with the STOP task only".
  - Effect: "current consumption stays higher than expected".
  - Workaround: "Trigger TASKS_SHUTDOWN after TASKS_STOP, or in its place."

The task wants the timer stopped between bursts so it draws as little current as possible, so stopping it with `TASKS_STOP` alone would defeat the purpose. The code triggers `TASKS_STOP` and then `TASKS_SHUTDOWN` after every burst.

Two design choices follow from this:

1. **Capture before shutting down.** The count is latched into `CC[0]` with `TASKS_CAPTURE[0]` and read *before* STOP/SHUTDOWN. That way the result does not depend on what SHUTDOWN does to the internal counter.
2. **Clear before every start.** `TASKS_CLEAR` is triggered before each `TASKS_START`, so every burst is measured from 0 no matter what state STOP/SHUTDOWN left the counter in.

No other TIMER erratum applies to revision 3. A text search of the errata for "timer" found only one other hit, an NFCT erratum (Anomaly 190), and this code does not use NFCT.

## How the code works

- **TIMER1 at 1 MHz:** `MODE = Timer`, `BITMODE = 32 bit` and `PRESCALER = 4`, because f = 16 MHz / 2^4 = 1 MHz. One tick is 1 µs, and a 32-bit counter wraps after about 71.6 minutes, which is far longer than any burst.
- **The measurement:** CLEAR, START, `do_work()`, CAPTURE[0], read `CC[0]`, STOP, SHUTDOWN (Anomaly 78 workaround).
- **The one-second delay:** a busy-wait would keep the CPU and the high-frequency clock running and waste current. So the delay uses **RTC2**, clocked by the 32.768 kHz low-frequency clock (the internal LFRC oscillator, so no external crystal is needed). The CPU sleeps with `__WFE()` until the RTC's COMPARE0 event fires. The RTC interrupt is enabled in the peripheral but not in the NVIC, and `SEVONPEND` is set, so the event wakes the core without running an interrupt handler.
- **The result:** the last burst time is kept in the `volatile` variable `g_last_burst_us`, so a debugger can read it. Replace this with your own output (UART, RTT, ...) if you need one.

## main.c

```c
/*
 * main.c - nRF52840 (revision 3), bare metal, nrf.h register definitions only.
 *
 * Measures how long do_work() takes using TIMER1 at 1 MHz (1 tick = 1 us).
 * The timer is stopped and shut down between bursts to minimise current.
 * The one-second pause between bursts is spent asleep, woken by RTC2.
 */

#include <stdint.h>
#include "nrf.h"

/* Last measured burst duration in microseconds (read it with a debugger). */
volatile uint32_t g_last_burst_us;

/* The work to be timed. Weak default so the file builds on its own;
 * provide your own do_work() elsewhere to override it. */
__attribute__((weak)) void do_work(void)
{
    for (volatile uint32_t i = 0; i < 10000u; i++) {
        __NOP();
    }
}

/* ------------------------------------------------------------------ */
/* TIMER1: 1 MHz, 32-bit, timer mode                                   */
/* ------------------------------------------------------------------ */
static void timer1_init(void)
{
    NRF_TIMER1->TASKS_STOP     = 1;
    /* Workaround for nordic-nrf52-timer-stop-only-high-current
     * (nRF52840-Rev3-Errata v1.4, Anomaly 78): STOP alone leaves current
     * consumption high, so also trigger SHUTDOWN. */
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    NRF_TIMER1->MODE      = TIMER_MODE_MODE_Timer << TIMER_MODE_MODE_Pos;
    NRF_TIMER1->BITMODE   = TIMER_BITMODE_BITMODE_32Bit << TIMER_BITMODE_BITMODE_Pos;
    NRF_TIMER1->PRESCALER = 4u;          /* 16 MHz / 2^4 = 1 MHz */
    NRF_TIMER1->SHORTS    = 0u;          /* no shortcuts */
    NRF_TIMER1->INTENCLR  = 0xFFFFFFFFu; /* no interrupts */
    NRF_TIMER1->EVENTS_COMPARE[0] = 0;
}

/* Run do_work() once and return its duration in microseconds. */
static uint32_t measure_burst_us(void)
{
    NRF_TIMER1->TASKS_CLEAR = 1;         /* every burst starts counting from 0 */
    NRF_TIMER1->TASKS_START = 1;

    do_work();

    NRF_TIMER1->TASKS_CAPTURE[0] = 1;    /* latch the count into CC[0] ... */
    uint32_t ticks = NRF_TIMER1->CC[0];  /* ... and read it before stopping */

    NRF_TIMER1->TASKS_STOP     = 1;
    /* Workaround for nordic-nrf52-timer-stop-only-high-current
     * (nRF52840-Rev3-Errata v1.4, Anomaly 78): STOP alone leaves current
     * consumption high, so trigger SHUTDOWN after STOP. */
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    return ticks;                        /* 1 tick = 1 us */
}

/* ------------------------------------------------------------------ */
/* Low-power one-second delay: LFCLK + RTC2 + WFE                      */
/* ------------------------------------------------------------------ */
#define RTC_FREQ_HZ      32768u
#define RTC_COUNTER_MASK 0x00FFFFFFu     /* RTC counter is 24 bits */

static void lfclk_rtc2_init(void)
{
    /* Start the low-frequency clock from the internal RC oscillator. */
    NRF_CLOCK->LFCLKSRC = CLOCK_LFCLKSRC_SRC_RC << CLOCK_LFCLKSRC_SRC_Pos;
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_LFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_LFCLKSTARTED == 0) {
        /* wait for the LFCLK to run */
    }
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;

    NRF_RTC2->TASKS_STOP  = 1;
    NRF_RTC2->PRESCALER   = 0u;          /* 32768 Hz tick */
    NRF_RTC2->TASKS_CLEAR = 1;
    NRF_RTC2->EVENTS_COMPARE[0] = 0;
    NRF_RTC2->EVTENSET = RTC_EVTEN_COMPARE0_Msk;
    /* Enable the interrupt in the peripheral only (not in the NVIC):
     * with SEVONPEND the pending IRQ wakes WFE without running a handler. */
    NRF_RTC2->INTENSET = RTC_INTENSET_COMPARE0_Msk;
    NVIC_DisableIRQ(RTC2_IRQn);
    NVIC_ClearPendingIRQ(RTC2_IRQn);
    SCB->SCR |= SCB_SCR_SEVONPEND_Msk;

    NRF_RTC2->TASKS_START = 1;
}

static void sleep_seconds(uint32_t seconds)
{
    for (uint32_t s = 0; s < seconds; s++) {
        NRF_RTC2->EVENTS_COMPARE[0] = 0;
        (void)NRF_RTC2->EVENTS_COMPARE[0];   /* make sure the clear has taken effect */
        NRF_RTC2->CC[0] = (NRF_RTC2->COUNTER + RTC_FREQ_HZ) & RTC_COUNTER_MASK;

        while (NRF_RTC2->EVENTS_COMPARE[0] == 0) {
            __WFE();                         /* sleep until an event arrives */
        }

        NRF_RTC2->EVENTS_COMPARE[0] = 0;
        (void)NRF_RTC2->EVENTS_COMPARE[0];
        NVIC_ClearPendingIRQ(RTC2_IRQn);
    }
}

/* ------------------------------------------------------------------ */
int main(void)
{
    timer1_init();
    lfclk_rtc2_init();

    for (;;) {
        g_last_burst_us = measure_burst_us(); /* TIMER1 is stopped + shut down after this */
        sleep_seconds(1u);                    /* one-second low-power pause */
    }
}
```
