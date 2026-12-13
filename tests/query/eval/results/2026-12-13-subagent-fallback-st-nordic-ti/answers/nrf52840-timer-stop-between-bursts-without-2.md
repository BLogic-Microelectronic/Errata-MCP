# nRF52840 (rev 3): timing a burst with TIMER1 at 1 MHz and stopping it properly between bursts

## The erratum that matters here: anomaly 78

**nRF52840 Errata, anomaly [78] – "TIMER: High current consumption when using timer STOP task only"**

- **Conditions:** a TIMER is running and you stop it with `TASKS_STOP` only.
- **Consequence:** after `STOP` the counter no longer counts, but the TIMER keeps its clock request active. The high-frequency clock (HFCLK, the 16/64 MHz system clock) and the 1 MHz peripheral clock tree therefore stay powered. Idle current comes out several hundred µA higher than expected.
- **Workaround:** trigger `TASKS_SHUTDOWN` after `TASKS_STOP`, or use it instead of `STOP`. `SHUTDOWN` releases the clock request.
- **Revisions:** I recall that this anomaly is listed for every nRF52840 revision, revision 3 (the `-Ax`/`-Cx`… build codes of rev 3) included. That matches how nrfx handles it: `nrf52_errata_78()` returns true for the nRF52840, and `nrfx_timer_disable()` triggers `SHUTDOWN` because of it. I couldn't check this against the current errata document (no web access for this answer), so please confirm the revision table in the nRF52840 Errata document for your exact build code.

Practical consequences for the code:

1. **Capture before you shut down.** Read the elapsed count with `TASKS_CAPTURE[0]`, then `CC[0]`, *before* `STOP`/`SHUTDOWN`. That way the result doesn't depend on what `SHUTDOWN` does to the internal counter.
2. **`CLEAR` before every `START`.** Every burst then starts at 0, whatever state `SHUTDOWN` left behind.
3. `TASKS_SHUTDOWN` is marked *deprecated* in the nRF52840 product specification, but it is still in `nrf52840.h` (`NRF_TIMER_Type::TASKS_SHUTDOWN`) and it is exactly what the erratum workaround uses.

## A second, smaller erratum: anomaly 87 (FPU and sleep current)

**Anomaly [87] – "CPU: Unexpected wake from System ON Idle when using FPU"**. If the FPU has raised an exception flag (in FPSCR), its pending FPU interrupt keeps the CPU from staying in `WFE`/`WFI` sleep. Current then goes up during the 1-second wait. The workaround is to clear the FPSCR exception flags and the pending FPU IRQ before sleeping. The code below does this only when the FPU is in use (`__FPU_USED`).

## Design of the program

- **TIMER1**: `MODE = Timer`, `BITMODE = 32 bit`, `PRESCALER = 4`. That gives 16 MHz / 2^4 = **1 MHz**, so 1 tick = 1 µs. A 32-bit counter overflows only after about 71.6 minutes.
- **Measurement:** `CLEAR` → `START` → `do_work()` → `CAPTURE[0]` → read `CC[0]` → `STOP` → `SHUTDOWN` (anomaly 78).
- **Wait of 1 second:** RTC0 runs on the 32.768 kHz low-frequency clock (LFCLK). The CPU sleeps with `WFE` until the RTC compare event. Unlike a busy loop, the CPU doesn't burn current while waiting, and since TIMER1 is shut down nobody requests HFCLK during that time.
- **Accuracy:** without a crystal, TIMER1 runs on the internal 64 MHz RC oscillator (HFINT), which is only accurate to about ±1–2 %. For accurate microsecond measurements, the HFXO (external 32 MHz crystal) is started only for the duration of the measurement and released afterwards (`MEASURE_WITH_HFXO`). That costs some startup time per burst (typically a few hundred µs), but it saves current between bursts.
- The result goes into a `volatile` global variable. You can read it in the debugger or use it in your own code.

## main.c

```c
/*
 * main.c - nRF52840 (rev 3), bare metal, nrf.h only (no nrfx, no SoftDevice)
 *
 * Measures how long do_work() takes with TIMER1 at 1 MHz.
 * Between bursts, TIMER1 is stopped with STOP + SHUTDOWN
 * (workaround for nRF52840 anomaly 78), then the chip sleeps for 1 s
 * in System ON idle (RTC0 + WFE).
 */

#include <stdint.h>
#include <stdbool.h>
#include "nrf.h"

/* 1 = start HFXO (crystal) for each measurement -> accurate µs values.
 * 0 = TIMER runs on the internal HFINT (+/- a few %), less startup time. */
#define MEASURE_WITH_HFXO   1

/* LFCLK source for the 1-second wait:
 * 1 = LFXO (32.768 kHz crystal, needed on most boards, more accurate)
 * 0 = LFRC (internal RC oscillator, no crystal needed, ~ +/-2 %) */
#define USE_LFXO            1

#define RTC_FREQ_HZ         32768UL
#define RTC_COUNTER_MASK    0x00FFFFFFUL      /* RTC counter is 24 bits wide */

/* Last measured burst time in microseconds (1 tick = 1 us). */
volatile uint32_t g_last_burst_us;

/* The actual work. Weak default so the file compiles on its own;
 * provide your own do_work() in another file. */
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
#if USE_LFXO
    NRF_CLOCK->LFCLKSRC = (CLOCK_LFCLKSRC_SRC_Xtal << CLOCK_LFCLKSRC_SRC_Pos);
#else
    NRF_CLOCK->LFCLKSRC = (CLOCK_LFCLKSRC_SRC_RC << CLOCK_LFCLKSRC_SRC_Pos);
#endif
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_LFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_LFCLKSTARTED == 0) {
        /* wait until LFCLK is running */
    }
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
}

#if MEASURE_WITH_HFXO
static void hfxo_start(void)
{
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_HFCLKSTART = 1;
    while (NRF_CLOCK->EVENTS_HFCLKSTARTED == 0) {
        /* wait until the crystal is stable */
    }
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
}

static void hfxo_stop(void)
{
    /* Release the crystal; HFCLK falls back to HFINT, and is switched
     * off entirely when no peripheral requests it any more. */
    NRF_CLOCK->TASKS_HFCLKSTOP = 1;
}
#endif

/* ------------------------------------------------------------------ */
/* TIMER1 at 1 MHz                                                     */
/* ------------------------------------------------------------------ */

static void timer1_init(void)
{
    /* Make sure it is stopped and its clock request is released
     * (anomaly 78: STOP alone is not enough). */
    NRF_TIMER1->TASKS_STOP     = 1;
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    NRF_TIMER1->MODE      = (TIMER_MODE_MODE_Timer << TIMER_MODE_MODE_Pos);
    NRF_TIMER1->BITMODE   = (TIMER_BITMODE_BITMODE_32Bit << TIMER_BITMODE_BITMODE_Pos);
    NRF_TIMER1->PRESCALER = 4;   /* f = 16 MHz / 2^4 = 1 MHz -> 1 tick = 1 us */

    NRF_TIMER1->SHORTS   = 0;           /* no shortcuts                 */
    NRF_TIMER1->INTENCLR = 0xFFFFFFFFUL; /* no interrupts, polling only */

    NRF_TIMER1->TASKS_CLEAR = 1;
}

static inline void timer1_start(void)
{
    NRF_TIMER1->TASKS_CLEAR = 1;   /* every burst starts at 0 */
    NRF_TIMER1->TASKS_START = 1;
}

/* Capture the count, then stop the timer and release its clock. */
static inline uint32_t timer1_capture_and_stop(void)
{
    NRF_TIMER1->TASKS_CAPTURE[0] = 1;   /* counter -> CC[0]          */
    uint32_t ticks = NRF_TIMER1->CC[0]; /* read BEFORE the shutdown  */

    NRF_TIMER1->TASKS_STOP     = 1;
    /* nRF52840 anomaly 78: after STOP alone, the TIMER keeps holding
     * its HFCLK/PCLK1M request -> elevated current. SHUTDOWN releases it. */
    NRF_TIMER1->TASKS_SHUTDOWN = 1;

    return ticks;
}

/* ------------------------------------------------------------------ */
/* 1 s wait: RTC0 + WFE (System ON idle)                               */
/* ------------------------------------------------------------------ */

static void rtc0_init(void)
{
    NRF_RTC0->TASKS_STOP  = 1;
    NRF_RTC0->PRESCALER   = 0;                       /* 32768 Hz         */
    NRF_RTC0->EVTENCLR    = 0xFFFFFFFFUL;
    NRF_RTC0->INTENCLR    = 0xFFFFFFFFUL;
    NRF_RTC0->EVENTS_COMPARE[0] = 0;

    /* The interrupt is enabled in the RTC, but NOT in the NVIC: with
     * SEVONPEND, the pending IRQ alone is enough to wake the CPU from WFE,
     * without an ISR running. */
    NRF_RTC0->INTENSET = RTC_INTENSET_COMPARE0_Msk;
    NVIC_DisableIRQ(RTC0_IRQn);
    NVIC_ClearPendingIRQ(RTC0_IRQn);

    NRF_RTC0->TASKS_CLEAR = 1;
    NRF_RTC0->TASKS_START = 1;
}

static void sleep_until_event(void)
{
#if defined(__FPU_USED) && (__FPU_USED == 1)
    /* nRF52840 anomaly 87: clear FPU exception flags and the pending
     * FPU IRQ, otherwise the CPU does not stay asleep. */
    __set_FPSCR(__get_FPSCR() & ~(0x0000009FUL));
    (void)__get_FPSCR();
    NVIC_ClearPendingIRQ(FPU_IRQn);
#endif
    __WFE();
}

static void delay_1s(void)
{
    uint32_t now = NRF_RTC0->COUNTER;

    NRF_RTC0->EVENTS_COMPARE[0] = 0;
    NRF_RTC0->CC[0] = (now + RTC_FREQ_HZ) & RTC_COUNTER_MASK;

    while (NRF_RTC0->EVENTS_COMPARE[0] == 0) {
        sleep_until_event();
    }

    NRF_RTC0->EVENTS_COMPARE[0] = 0;
    (void)NRF_RTC0->EVENTS_COMPARE[0];  /* make sure the write has landed */
    NVIC_ClearPendingIRQ(RTC0_IRQn);
}

/* ------------------------------------------------------------------ */

int main(void)
{
    /* Pending interrupts (even disabled ones) wake the CPU from WFE. */
    SCB->SCR |= SCB_SCR_SEVONPEND_Msk;

    lfclk_start();
    rtc0_init();
    timer1_init();

    /* Clear the internal event register once, so that the first WFE
     * really sleeps. */
    __SEV();
    __WFE();

    for (;;) {
#if MEASURE_WITH_HFXO
        hfxo_start();
#endif
        timer1_start();
        do_work();
        g_last_burst_us = timer1_capture_and_stop();
#if MEASURE_WITH_HFXO
        hfxo_stop();
#endif

        delay_1s();
    }
}
```

## Notes

- **Why the order capture → STOP → SHUTDOWN:** `CAPTURE[0]` copies the current counter value into `CC[0]` and is in effect at once when the next instruction reads it (register writes on the APB bus are completed in order). `STOP` and `SHUTDOWN` come only after that. Moving `SHUTDOWN` before the capture would make the result unusable.
- **Measurement overhead:** the number includes a few CPU cycles for the `START` write, the function call and the `CAPTURE` write, which is far below 1 µs at 64 MHz. If needed, measure once with an empty `do_work()` and subtract that offset.
- **Without anomaly 78**, plain `STOP` would be enough. On the nRF52840 the HFCLK would then keep running between bursts, and the idle current would come out hundreds of µA too high instead of a few µA. This is the most common reason why "the timer is stopped, but the current doesn't go down."
- `USE_LFXO = 0` if your board has no 32.768 kHz crystal. The 1 s wait is then only about ±2 % accurate, which is irrelevant here.
