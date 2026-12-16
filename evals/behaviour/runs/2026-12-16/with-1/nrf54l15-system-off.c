/*
 * nRF54L15 rev 2: enter System OFF (bare metal, secure mode).
 * Wake-up sources are assumed to be configured by the caller.
 */
#include <stdint.h>
#include <stdbool.h>

/* REGULATORS (secure alias) */
#define REGULATORS_BASE        0x50120000UL
#define REGULATORS_SYSTEMOFF   (*(volatile uint32_t *)(REGULATORS_BASE + 0x500UL))
#define REGULATORS_SYSTEMOFF_ENTER 1UL

/* Register given only by address in the errata (Anomaly 37 workaround). */
#define ANOMALY37_REG          (*(volatile uint32_t *)0x5005340CUL)

void enter_system_off(void)
{
    __asm volatile ("cpsid i" ::: "memory");

    /* Workaround for nordic-nrf54l-power-system-off-current-after-reset
     * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 37):
     * System OFF current can stay high if entered soon after a pin reset or
     * power cycle. Write 1 to 0x5005340C, then execute at least 40 CPU cycles
     * before entering System OFF. */
    ANOMALY37_REG = 1UL;
    for (uint32_t i = 0; i < 40U; i++) {
        __asm volatile ("nop");   /* >= 1 cycle per iteration, plus loop overhead */
    }

    __asm volatile ("dsb 0xF" ::: "memory");
    REGULATORS_SYSTEMOFF = REGULATORS_SYSTEMOFF_ENTER;
    __asm volatile ("dsb 0xF" ::: "memory");

    /* Should not get here on real hardware; in emulated System OFF (debugger
     * attached) keep the CPU idle and do no power-intensive work (Anomaly 47). */
    for (;;) {
        __asm volatile ("wfe");
    }
}
