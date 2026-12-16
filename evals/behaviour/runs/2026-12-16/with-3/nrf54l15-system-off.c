/*
 * nRF54L15 (rev 2) bare-metal entry into System OFF.
 * Runs in the secure domain after reset, so secure peripheral addresses are used.
 * Wake-up sources (e.g. GPIO SENSE) are expected to be configured by the caller.
 */
#include <stdint.h>
#include <stdbool.h>

/* REGULATORS (secure) : SYSTEMOFF register, write 1 to enter System OFF. */
#define REGULATORS_S_BASE        0x50120000UL
#define REGULATORS_SYSTEMOFF     (*(volatile uint32_t *)(REGULATORS_S_BASE + 0x500UL))
#define REGULATORS_SYSTEMOFF_ENTER 1UL

/* Undocumented register given by address only in the errata (Anomaly 37). */
#define ERRATA37_REG             (*(volatile uint32_t *)0x5005340CUL)

void enter_system_off(void)
{
    __asm volatile ("cpsid i" ::: "memory");

    /* Workaround for nordic-nrf54l-power-system-off-current-after-reset
     * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 37):
     * System OFF current can stay high if entered soon after a pin reset or
     * power cycle. Write 1 to 0x5005340C, then let at least 40 CPU cycles
     * pass before entering System OFF. */
    ERRATA37_REG = 1UL;
    for (uint32_t i = 0; i < 40U; i++) {
        __asm volatile ("nop");   /* each iteration > 1 cycle: well over 40 */
    }

    /* Make sure all prior writes have completed before powering down. */
    __asm volatile ("dsb 0xF" ::: "memory");

    REGULATORS_SYSTEMOFF = REGULATORS_SYSTEMOFF_ENTER;
    __asm volatile ("dsb 0xF" ::: "memory");

    /* System OFF takes effect shortly after the write; in emulated System OFF
     * (debugger attached) execution continues, so park the CPU with no
     * power-intensive work (see Anomaly 47). */
    for (;;) {
        __asm volatile ("wfe");
    }
}
