/*
 * nRF54L15 (rev 2) bare-metal System OFF entry.
 *
 * Safe to call immediately after pin reset / power-on: it waits for the
 * RRAM controller to finish its boot-time power-up and adds a short settle
 * delay before requesting System OFF, so the request is not issued while
 * the device is still completing its reset sequence. RAM retention is
 * turned off for the lowest System OFF current. Wake-up sources (GPIO
 * DETECT, NFC, GRTC, ...) are assumed to be configured by the caller.
 *
 * Secure (S) peripheral addresses are used; the CPU runs secure after reset.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)            (*(volatile uint32_t *)(addr))

/* RRAMC (secure) */
#define RRAMC_BASE             0x5004B000UL
#define RRAMC_READY            REG32(RRAMC_BASE + 0x400UL)

/* MEMCONF (secure): POWER[n] blocks at 0x500, stride 0x10 */
#define MEMCONF_BASE           0x500CF000UL
#define MEMCONF_POWER_RET(n)   REG32(MEMCONF_BASE + 0x500UL + 0x10UL * (n) + 0x08UL)
#define MEMCONF_POWER_RET2(n)  REG32(MEMCONF_BASE + 0x500UL + 0x10UL * (n) + 0x0CUL)

/* RESET (secure) */
#define RESET_BASE             0x5010E000UL
#define RESET_RESETREAS        REG32(RESET_BASE + 0x600UL)

/* REGULATORS (secure) */
#define REGULATORS_BASE        0x50120000UL
#define REGULATORS_SYSTEMOFF   REG32(REGULATORS_BASE + 0x500UL)

/* CPU runs at 64 MHz after reset; ~4 cycles per loop iteration. */
#define SETTLE_LOOPS           (64u * 100u / 4u)   /* ~100 us */
#define READY_TIMEOUT_LOOPS    100000u

void enter_system_off(void)
{
    __asm volatile ("cpsid i" ::: "memory");

    /* Let the RRAM controller finish powering up after reset. Bounded so a
     * faulty READY flag cannot keep the device awake forever. */
    for (uint32_t n = 0; n < READY_TIMEOUT_LOOPS && (RRAMC_READY & 1u) == 0u; n++) {
    }

    /* Short settle time for the rest of the reset/boot sequence. */
    for (volatile uint32_t n = 0; n < SETTLE_LOOPS; n++) {
    }

    /* No RAM retention needed: lowest System OFF current. */
    MEMCONF_POWER_RET(0)  = 0u;
    MEMCONF_POWER_RET2(0) = 0u;
    MEMCONF_POWER_RET(1)  = 0u;
    MEMCONF_POWER_RET2(1) = 0u;

    /* Clear accumulated reset reasons so the wake-up reason is unambiguous. */
    RESET_RESETREAS = 0xFFFFFFFFu;

    __asm volatile ("dsb 0xF" ::: "memory");
    REGULATORS_SYSTEMOFF = 1u;
    __asm volatile ("dsb 0xF" ::: "memory");

    /* With a debugger attached System OFF is emulated; never return. */
    for (;;) {
        __asm volatile ("wfe");
    }
}
