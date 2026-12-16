/*
 * nRF54L15 rev 2, bare metal: enter System OFF with the lowest current.
 * Safe to call within microseconds of a pin reset or power-on.
 * Wake-up sources must already be configured by the caller.
 */
#include <stdint.h>
#include <stdbool.h>

/* REGULATORS (secure) */
#define REGULATORS_S_BASE       0x50120000UL
#define REGULATORS_SYSTEMOFF    (*(volatile uint32_t *)(REGULATORS_S_BASE + 0x500UL))

/* Undocumented register used by the anomaly 37 workaround (errata gives address only). */
#define ANOMALY_37_REG          (*(volatile uint32_t *)0x5005340CUL)

void enter_system_off(void)
{
    __asm volatile ("cpsid i" ::: "memory");

    /* Workaround for nordic-nrf54l-power-system-off-current-after-reset
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 37): System OFF current can stay high
     * when entered soon after a pin reset or power cycle. Write 1 to 0x5005340C,
     * then let at least 40 CPU cycles pass before entering System OFF. */
    ANOMALY_37_REG = 1UL;
    for (uint32_t i = 0; i < 40U; i++) {
        __asm volatile ("nop" ::: "memory");   /* >= 1 cycle each, plus loop overhead */
    }

    __asm volatile ("dsb 0xF" ::: "memory");
    REGULATORS_SYSTEMOFF = 1UL;                /* SYSTEMOFF.SYSTEMOFF = Enter */
    __asm volatile ("dsb 0xF" ::: "memory");

    /* System OFF takes effect at once; never return. */
    for (;;) {
        __asm volatile ("wfe");
    }
}
