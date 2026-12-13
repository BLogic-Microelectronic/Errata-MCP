# nRF52840 (rev 3): timing bursts of work with TIMER1, low-current stop between bursts

## Erratum that applies

The errata lookup for nRF52840 revision 3 and the TIMER peripheral returned one entry that this code hits directly:

- **`nordic-nrf52-timer-stop-only-high-current`** (nRF52840 Rev 3 Errata v1.4, Anomaly 78), *"Stopping a TIMER with STOP alone leaves current consumption high"*.
  - Trigger: *"The timer was started with START"* and *"It is then stopped with the STOP task only"*.
  - Workaround: *"Trigger TASKS_SHUTDOWN after TASKS_STOP, or in its place."*
  - It affects revisions 1, 2 and 3 and is not fixed in any revision, so rev 3 needs the workaround.

Stopping the timer between bursts to save current is exactly the trigger. A plain `TASKS_STOP` would leave the timer's clock request active and the current high. The code below triggers `TASKS_STOP` and then `TASKS_SHUTDOWN` after every measurement. `TASKS_SHUTDOWN` is marked "deprecated" in the nRF52840 product specification, but the MDK `nrf.h` still defines it and the erratum requires it.

Two consequences of using SHUTDOWN:
- After SHUTDOWN, the timer is restarted with `TASKS_START` as usual. The code does not rely on the counter value surviving a SHUTDOWN: it triggers `TASKS_CLEAR` before every `TASKS_START`, so each burst starts from 0.
- The result is read with `TASKS_CAPTURE[0]` into `CC[0]` *before* STOP/SHUTDOWN, so the captured value is safe whatever SHUTDOWN does to the internal counter.

None of the other rev 3 errata in the list concern TIMER, RTC or the delay used here.

## How it works

- **TIMER1 at 1 MHz.** A TIMER is clocked from the 16 MHz high-frequency clock (HFCLK). `PRESCALER = 4` divides it by 2^4 = 16, giving 1 MHz, so one tick is 1 µs. `BITMODE = 32` gives a 32-bit counter, which wraps after about 71.6 minutes. That is far longer than any burst you would time this way.
- **Measuring one burst.** `TASKS_CLEAR` → `TASKS_START` → `do_work()` → `TASKS_CAPTURE[0]` → read `CC[0]` → `TASKS_STOP` + `TASKS_SHUTDOWN` (Anomaly 78).
- **One-second delay.** The delay does not use TIMER1, since that would keep it running. It uses RTC0 on the 32.768 kHz low-frequency clock (LFCLK). The CPU sleeps with `WFE` until RTC0's COMPARE[0] event. The RTC interrupt is enabled in the peripheral (`INTENSET`) but *not* in the NVIC. With `SEVONPEND` set, the pending interrupt still wakes `WFE` without needing an interrupt handler. This uses far less current than a busy-wait loop.
- **Accuracy note.** By default HFCLK comes from the internal RC oscillator (HFINT), whose tolerance is a few percent. For µs-accurate results, define `USE_HFXO` to 1 so the code starts the external 32 MHz crystal (HFXO) before each measurement and releases it afterwards. That costs extra current and a start-up time of a few hundred µs per burst. LFCLK uses the internal RC (LFRC), so the code needs no 32 kHz crystal. Switch `LFCLKSRC` to `Xtal` if your board has one.

## main.c

```c
/*
 * main.c - nRF52840 (revision 3), bare metal, nrf.h register access only.
 *
 * Measures how long do_work() takes with TIMER1 at 1 MHz, stops TIMER1
 * between bursts in its lowest-current state, and repeats once per second.
 *
 * Silicon errata taken into account (nRF52840 Rev 3 Errata v1.4):
 *   - nordic-nrf52-timer-stop-only-high-current (Anomaly 78):
 *     stopping a TIMER with TASKS_STOP alone leaves current consumption
 *     high; TASKS_SHUTDOWN must be triggered after (or instead of) STOP.
 */

#include <stdint.h>
#include <stdbool.h>
#include "nrf.h"

/* Set to 1 to run HFCLK from the external 32 MHz crystal during each
 * measurement (accurate 1 MHz ticks; costs extra current and start-up time).
 * Left at 0, TIMER1 is clocked from the internal HFINT oscillator. */
#ifndef USE_HFXO
#define USE_HFXO 0
#endif

#define RTC_FREQ_HZ        32768UL
#define RTC_COUNTER_MASK   0x00FFFFFFUL   /* RTC counter is 24 bits */

/* Last measured burst duration in microseconds (1 tick = 1 us).
 * volatile so it is easy to watch from a debugger. */
volatile uint32_t g_last_burst_us;

/* ------------------------------------------------------------------------ */
/* The work being timed. Replace with your own; this stub just burns time.  */
/* ------------------------------------------------------------------------ */
void do_work(void)
{
    for (volatile uint32_t i = 0; i < 10000UL; i++) {
        __NOP();
    }
}

/* ------------------------------------------------------------------------ */
/* Clocks                                                                   */
/* ------------------------------------------------------------------------ */
static void lfclk_start(void)
{
    /* LFCLK from the internal 32.768 kHz RC oscillator (no crystal needed).
     * Use CLOCK_LFCLKSRC_SRC_Xtal instead if the board has a 32 kHz crystal. */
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
        /* wait for the crystal to stabilise */
    }
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
}

static void hfxo_stop(void)
{
    /* Release the crystal; HFCLK falls back to HFINT only when needed. */
    NRF_CLOCK->TASKS_HFCLKSTOP = 1;
}
#endif

/* ------------------------------------------------------------------------ */
/* TIMER1: 1 MHz, 32-bit, used only while a burst is being measured         */
/* ------------------------------------------------------------------------ */
static void timer1_stop_low_power(void)
{
    NRF_TIMER1->TASKS_STOP = 1;
    /* Workaround for nordic-nrf52-timer-stop-only-high-current
     * (nRF52840-Rev3-Errata v1.4, Anomaly 78): STOP alone leaves the
     * timer drawing extra current; trigger SHUTDOWN after STOP. */
    NRF_TIMER1->TASKS_SHUTDOWN = 1;
}

static void timer1_init(void)
{
    /* Make sure it is not running before reconfiguring it. */
    timer1_stop_low_power();

    NRF_TIMER1->MODE      = (TIMER_MODE_MODE_Timer << TIMER_MODE_MODE_Pos);
    NRF_TIMER1->BITMODE   = (TIMER_BITMODE_BITMODE_32Bit << TIMER_BITMODE_BITMODE_Pos);
    NRF_TIMER1->PRESCALER = 4;   /* f = 16 MHz / 2^4 = 1 MHz -> 1 tick = 1 us */
    NRF_TIMER1->SHORTS    = 0;   /* no automatic clear/stop on compare */
    NRF_TIMER1->INTENCLR  = 0xFFFFFFFFUL;  /* polled, no interrupts */

    NRF_TIMER1->TASKS_CLEAR = 1;
}

/* Times one call of do_work(); returns the duration in microseconds. */
static uint32_t measure_burst_us(void)
{
#if USE_HFXO
    hfxo_start();
#endif

    /* Counter starts from 0 each burst (do not rely on its value after
     * SHUTDOWN). */
    NRF_TIMER1->TASKS_CLEAR = 1;
    NRF_TIMER1->TASKS_START = 1;

    do_work();

    /* Copy the running count into CC[0] before stopping the timer. */
    NRF_TIMER1->TASKS_CAPTURE[0] = 1;
    uint32_t ticks = NRF_TIMER1->CC[0];

    /* Lowest-current stop between bursts (STOP + SHUTDOWN, Anomaly 78). */
    timer1_stop_low_power();

#if USE_HFXO
    hfxo_stop();
#endif

    return ticks;   /* 1 tick = 1 us */
}

/* ------------------------------------------------------------------------ */
/* RTC0: low-power 1 s delay, CPU sleeps in WFE                             */
/* ------------------------------------------------------------------------ */
static void rtc0_init(void)
{
    NRF_RTC0->TASKS_STOP = 1;
    NRF_RTC0->PRESCALER  = 0;   /* 32768 Hz counter */
    NRF_RTC0->EVTENCLR   = 0xFFFFFFFFUL;
    NRF_RTC0->INTENCLR   = 0xFFFFFFFFUL;

    /* Interrupt enabled in the peripheral but NOT in the NVIC: the pending
     * IRQ wakes WFE (thanks to SEVONPEND) and no handler is needed. */
    NRF_RTC0->INTENSET   = RTC_INTENSET_COMPARE0_Msk;
    NVIC_DisableIRQ(RTC0_IRQn);
    NVIC_ClearPendingIRQ(RTC0_IRQn);

    SCB->SCR |= SCB_SCR_SEVONPEND_Msk;

    NRF_RTC0->TASKS_CLEAR = 1;
    NRF_RTC0->TASKS_START = 1;
}

static void delay_ms_lowpower(uint32_t ms)
{
    uint32_t ticks = (uint32_t)(((uint64_t)ms * RTC_FREQ_HZ) / 1000UL);
    if (ticks < 2) {
        ticks = 2;   /* COMPARE needs CC at least COUNTER + 2 to fire reliably */
    }

    NRF_RTC0->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC0->EVENTS_COMPARE[0];   /* make sure the clear has taken effect */
    NVIC_ClearPendingIRQ(RTC0_IRQn);

    NRF_RTC0->CC[0] = (NRF_RTC0->COUNTER + ticks) & RTC_COUNTER_MASK;

    while (NRF_RTC0->EVENTS_COMPARE[0] == 0) {
        __WFE();
    }

    NRF_RTC0->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC0->EVENTS_COMPARE[0];
    NVIC_ClearPendingIRQ(RTC0_IRQn);
}

/* ------------------------------------------------------------------------ */
int main(void)
{
    lfclk_start();
    rtc0_init();
    timer1_init();

    for (;;) {
        g_last_burst_us = measure_burst_us();
        /* TIMER1 is now STOPped and SHUT DOWN until the next burst. */

        delay_ms_lowpower(1000);
    }
}
```

## Notes

- The measured value includes a small fixed overhead: the `do_work()` call/return plus the register writes for START and CAPTURE, a few hundred ns at 64 MHz. To remove it, measure once with an empty `do_work()` and subtract that baseline.
- `system_nrf52840.c` from the nRF MDK, which runs before `main()`, already applies the errata workarounds that belong to start-up (for example the CLOCK-register erratum, Anomaly 36). Keep it in your build.
- If you later reuse TIMER1 elsewhere, every place that stops it should go through `timer1_stop_low_power()` so the Anomaly 78 workaround is never skipped.
