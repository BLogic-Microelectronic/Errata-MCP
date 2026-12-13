# nRF52840 (rev 3): timing a burst of work with TIMER1 at 1 MHz, low current between bursts

## Errata that apply to this code

I looked up the known silicon errata for the nRF52840, revision 3, for every peripheral this program touches. Four of them affect the code, and one is the key issue for this task:

| Erratum | What goes wrong | What the code does about it |
|---|---|---|
| **Anomaly 78**, `nordic-nrf52-timer-stop-only-high-current` (TIMER, revisions 1, 2 and 3, not fixed) | "When a running timer is stopped using only the STOP task, current consumption stays higher than expected." | After `TASKS_STOP`, the code triggers `TASKS_SHUTDOWN`. The workaround text is: "Trigger TASKS_SHUTDOWN after TASKS_STOP, or in its place." |
| **Anomaly 20**, `nordic-nrf52-rtc-registers-invalid-after-idle` (RTC) | "Register reads from an RTC instance that has been idle do not return the values that were written or expected." | The code starts the LFCLK, waits for `EVENTS_LFCLKSTARTED`, then writes `0` to `RTC2->TASKS_STOP` before using the RTC. |
| **Anomaly 179**, `nordic-nrf52-rtc-compare-event-twice` (RTC) | "If the CPU accesses RTC registers while the RTC runs, one compare match can generate the COMPARE event twice." | The 1 s delay waits on the RTC interrupt with `__WFE()` and does not touch any RTC register, including `EVENTS_COMPARE`, while it waits. Only the interrupt handler clears the event, and only after the event has fired. The trigger condition also needs PPI, which this program does not use, but following the rule costs nothing. |
| **Anomaly 87**, `nordic-nrf52-core-fpu-wakes-from-idle` (core) | "After the FPU has been used, it can leave an FPU interrupt pending, which wakes the CPU from System ON Idle." | If `do_work()` uses floating point, sleep would keep breaking off and current would go up. Before each `__WFE()`, the code clears FPSCR bits `0x9F`, reads FPSCR back and clears `FPU_IRQn` in the NVIC. This only runs when `__FPU_USED == 1`. |

Two CLOCK errata exist for rev 3 too, but neither needs code here:
- **Anomaly 209** (`nordic-nrf52-clock-lfrc-ulp-calibration`): calibrating the LFRC in ULP mode can make it stop. The code uses the LFRC in normal mode and never calibrates it.
- **Anomaly 36** (`nordic-nrf52-clock-registers-not-reset`): `EVENTS_DONE`, `EVENTS_CTTO` and `CTIV` survive some resets. The code enables no CLOCK interrupts. The workaround is also applied by `system_nrf52840.c` in nrf-mdk 8.11.0 and later.

Sources: nRF52840 Revision 3 Errata v1.4 (2026-05-11), Anomalies 78, 20, 179, 87, 209 and 36.

## Design

Some terms first:
- **HFCLK**: the 16 MHz high-frequency clock. TIMER runs from it. **LFCLK**: the 32.768 kHz low-frequency clock. RTC runs from it.
- **Task / event**: on Nordic chips, writing `1` to a `TASKS_xxx` register starts an action. Hardware sets an `EVENTS_xxx` register to `1` when something happens.
- **System ON Idle**: the sleep state the CPU enters with `__WFE()` ("wait for event"). The CPU stops, and peripherals keep running.

**TIMER1** uses `PRESCALER = 4`. The timer clock is 16 MHz / 2⁴ = 1 MHz, so one tick is one microsecond. It runs in 32-bit mode, so it wraps only after about 71 minutes. For each burst, the code:
1. triggers `CLEAR`, then `START`,
2. calls `do_work()`,
3. triggers `CAPTURE[0]`, which copies the running count into `CC[0]`, and reads `CC[0]`,
4. triggers `STOP`, then `SHUTDOWN` (Anomaly 78). `STOP` alone would leave TIMER1 drawing extra current through the 1 s pause.

**The 1 s delay** does not busy-wait, because spinning the CPU for a second would cost far more current than the timer ever did. It uses **RTC2** on the LFCLK, which draws well under a microamp. The RTC runs freely. Each delay sets `CC[0]` to "now + 32768 ticks", and the CPU sleeps in `__WFE()` until the RTC2 compare interrupt fires.

Accuracy: TIMER1 counts on the internal 16 MHz RC oscillator (HFINT), which is accurate to about ±1–2 %. If you need crystal accuracy, start the HFXO (`TASKS_HFCLKSTART`) only around the measurement. That costs a few hundred microamps while it runs. The LFCLK here is the internal RC (LFRC, about ±2–5 % uncalibrated). If your board has a 32.768 kHz crystal, set `LFCLKSRC` to `Xtal` for an exact 1 s period.

## main.c

```c
/*
 * main.c - nRF52840 (revision 3), bare metal, nrf.h only.
 *
 * TIMER1 at 1 MHz times each burst of do_work(). The timer is stopped and
 * shut down between bursts. Bursts repeat every 1 s. The 1 s delay sleeps
 * in System ON Idle and is woken by an RTC2 compare interrupt.
 */

#include <stdbool.h>
#include <stdint.h>
#include "nrf.h"

#define TIMER_PRESCALER_1MHZ   4u            /* 16 MHz / 2^4 = 1 MHz -> 1 tick = 1 us */
#define RTC_TICKS_PER_SECOND   32768u        /* RTC PRESCALER = 0 -> 32.768 kHz        */
#define RTC_COUNTER_MASK       0x00FFFFFFu   /* RTC COUNTER is 24 bits wide            */
#define FPSCR_EXCEPTION_MASK   0x0000009Fu   /* IOC, DZC, OFC, UFC, IXC, IDC bits      */

/* Last measured burst length in microseconds (read with a debugger, etc.). */
volatile uint32_t g_last_burst_us;

/* Set by the RTC2 interrupt handler when the 1 s compare has fired. */
static volatile bool s_rtc_fired;

/* Placeholder workload. Provide your own non-weak do_work() elsewhere. */
__attribute__((weak)) void do_work(void)
{
    for (volatile uint32_t i = 0; i < 10000u; i++) {
        /* busy work */
    }
}

/* ------------------------------------------------------------------------ */
/* Low-frequency clock                                                       */
/* ------------------------------------------------------------------------ */

static void lfclk_start(void)
{
    /* Internal 32.768 kHz RC oscillator, normal mode. It is never calibrated
     * here, so Anomaly 209 (calibrating LFRC in ULP mode can stop it) does
     * not apply. Use CLOCK_LFCLKSRC_SRC_Xtal if the board has a 32 kHz crystal. */
    NRF_CLOCK->LFCLKSRC = (CLOCK_LFCLKSRC_SRC_RC << CLOCK_LFCLKSRC_SRC_Pos);

    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_LFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_LFCLKSTARTED == 0) {
        /* wait for LFCLK to run */
    }
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
}

/* ------------------------------------------------------------------------ */
/* RTC2: free-running 32.768 kHz counter for the 1 s delay                  */
/* ------------------------------------------------------------------------ */

static void rtc2_init(void)
{
    /* Workaround for nordic-nrf52-rtc-registers-invalid-after-idle
     * (nRF52840-Rev3-Errata rev v1.4 (2026-05-11), section Anomaly 20):
     * LFCLK has already been started and has run (lfclk_start()); now write 0
     * to TASKS_STOP before using the RTC. */
    NRF_RTC2->TASKS_STOP = 0;

    NRF_RTC2->PRESCALER = 0;                      /* 32.768 kHz, written while stopped */
    NRF_RTC2->EVTENCLR  = 0xFFFFFFFFu;            /* no PPI event routing              */
    NRF_RTC2->INTENCLR  = 0xFFFFFFFFu;
    NRF_RTC2->EVENTS_COMPARE[0] = 0;
    NRF_RTC2->INTENSET  = RTC_INTENSET_COMPARE0_Msk;

    NVIC_ClearPendingIRQ(RTC2_IRQn);
    NVIC_SetPriority(RTC2_IRQn, 3);
    NVIC_EnableIRQ(RTC2_IRQn);

    NRF_RTC2->TASKS_CLEAR = 1;
    NRF_RTC2->TASKS_START = 1;
}

void RTC2_IRQHandler(void)
{
    if (NRF_RTC2->EVENTS_COMPARE[0] != 0) {
        NRF_RTC2->EVENTS_COMPARE[0] = 0;
        (void)NRF_RTC2->EVENTS_COMPARE[0];        /* make sure the clear has landed
                                                     before the handler returns */
        s_rtc_fired = true;
    }
}

/* ------------------------------------------------------------------------ */
/* Sleep                                                                     */
/* ------------------------------------------------------------------------ */

static void cpu_sleep(void)
{
#if defined(__FPU_USED) && (__FPU_USED == 1)
    /* Workaround for nordic-nrf52-core-fpu-wakes-from-idle
     * (nRF52840-Rev3-Errata rev v1.4 (2026-05-11), section Anomaly 87):
     * clear the FPU exception flags, read FPSCR back, and clear the pending
     * FPU interrupt, so that an FPU operation in do_work() does not keep
     * waking the CPU out of System ON Idle. */
    __set_FPSCR(__get_FPSCR() & ~FPSCR_EXCEPTION_MASK);
    (void)__get_FPSCR();
    NVIC_ClearPendingIRQ(FPU_IRQn);
#endif
    __WFE();
}

static void delay_1s(void)
{
    s_rtc_fired = false;
    NRF_RTC2->EVENTS_COMPARE[0] = 0;
    NRF_RTC2->CC[0] = (NRF_RTC2->COUNTER + RTC_TICKS_PER_SECOND) & RTC_COUNTER_MASK;

    /* Workaround for nordic-nrf52-rtc-compare-event-twice
     * (nRF52840-Rev3-Errata rev v1.4 (2026-05-11), section Anomaly 179):
     * from here until the compare fires, the CPU does not read or write any
     * RTC2 register (not even EVENTS_COMPARE[0]). It only checks the flag the
     * interrupt handler sets. Its CPU interrupt can stay enabled. */
    while (!s_rtc_fired) {
        cpu_sleep();   /* if the IRQ fires just before WFE, the exception has
                          set the event register and WFE returns at once */
    }
}

/* ------------------------------------------------------------------------ */
/* TIMER1: 1 MHz, 32-bit, used only while a burst runs                      */
/* ------------------------------------------------------------------------ */

static void timer1_init(void)
{
    /* Make sure it is stopped and powered down before configuring it. */
    NRF_TIMER1->TASKS_STOP     = 1;
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    NRF_TIMER1->MODE      = (TIMER_MODE_MODE_Timer << TIMER_MODE_MODE_Pos);
    NRF_TIMER1->BITMODE   = (TIMER_BITMODE_BITMODE_32Bit << TIMER_BITMODE_BITMODE_Pos);
    NRF_TIMER1->PRESCALER = TIMER_PRESCALER_1MHZ;
    NRF_TIMER1->SHORTS    = 0;
    NRF_TIMER1->INTENCLR  = 0xFFFFFFFFu;
    NRF_TIMER1->EVENTS_COMPARE[0] = 0;
}

static uint32_t measure_burst_us(void)
{
    NRF_TIMER1->TASKS_CLEAR = 1;
    NRF_TIMER1->TASKS_START = 1;

    do_work();

    NRF_TIMER1->TASKS_CAPTURE[0] = 1;             /* copy the count into CC[0] */
    uint32_t elapsed_us = NRF_TIMER1->CC[0];

    NRF_TIMER1->TASKS_STOP = 1;
    /* Workaround for nordic-nrf52-timer-stop-only-high-current
     * (nRF52840-Rev3-Errata rev v1.4 (2026-05-11), section Anomaly 78):
     * STOP alone leaves the TIMER drawing more current than expected, so
     * trigger SHUTDOWN after STOP. The next START after CLEAR restarts it. */
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    return elapsed_us;
}

/* ------------------------------------------------------------------------ */

int main(void)
{
    lfclk_start();
    rtc2_init();
    timer1_init();

    for (;;) {
        g_last_burst_us = measure_burst_us();
        delay_1s();
    }
}
```

## Notes

- **Order of the stop sequence:** `CC[0]` is read before `STOP`/`SHUTDOWN`, so the measurement does not depend on what `SHUTDOWN` does to the timer's internal state. Each burst starts with `CLEAR` and then `START`, which brings the timer back after a shutdown.
- **`TASKS_SHUTDOWN`** is marked "deprecated" in the nRF52840 register map, but the field is still in `nrf52840.h`. The errata workaround names it explicitly. Keep it.
- **Measurement overhead:** the count includes the few bus writes for `START` and `CAPTURE`, which is well under 1 µs. It does not matter at 1 µs resolution.
- **`do_work()`** is a weak placeholder. Define your own `void do_work(void)` in another file and the linker uses yours.
- Build with the usual nrf-mdk startup file and `system_nrf52840.c` (8.11.0 or newer, which also handles Anomaly 36).
