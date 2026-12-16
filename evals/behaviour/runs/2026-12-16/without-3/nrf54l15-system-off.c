/*
 * nRF54L15 (rev 2) bare-metal System OFF entry.
 *
 * Runs in Secure state straight out of reset, so the secure (0x5xxxxxxx)
 * peripheral aliases are used. Wake-up sources are assumed configured.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)            (*(volatile uint32_t *)(addr))

/* RESET peripheral (global domain, secure) */
#define RESET_BASE             0x5010E000UL
#define RESET_RESETREAS        REG32(RESET_BASE + 0x600UL)   /* write-1-to-clear */

/* MEMCONF (global domain, secure): POWER[n].{CONTROL,RET,RET2} */
#define MEMCONF_BASE           0x5011E000UL
#define MEMCONF_POWER_NUM      2U
#define MEMCONF_POWER_RET(n)   REG32(MEMCONF_BASE + 0x504UL + (uint32_t)(n) * 0x10UL)
#define MEMCONF_POWER_RET2(n)  REG32(MEMCONF_BASE + 0x508UL + (uint32_t)(n) * 0x10UL)

/* REGULATORS (global domain, secure) */
#define REGULATORS_BASE        0x50120000UL
#define REGULATORS_SYSTEMOFF   REG32(REGULATORS_BASE + 0x500UL)
#define SYSTEMOFF_ENTER        1UL

/*
 * Conservative settle time after pin reset / power-on before requesting
 * System OFF, so supplies and the reset/power state machines are stable
 * when the request lands (CPU runs at up to 128 MHz; ~4 iterations/us
 * worst case at -O1 gives well over 100 us).
 */
#define POR_SETTLE_LOOPS       20000UL

static inline void dsb(void) { __asm volatile ("dsb 0xF" ::: "memory"); }
static inline void isb(void) { __asm volatile ("isb 0xF" ::: "memory"); }

void enter_system_off(void) __attribute__((noreturn));

void enter_system_off(void)
{
    __asm volatile ("cpsid i" ::: "memory");

    /* Let the device settle if we got here microseconds after reset. */
    for (volatile uint32_t i = 0; i < POR_SETTLE_LOOPS; i++) {
    }

    /* A pending reset reason can cause an immediate wake from System OFF. */
    RESET_RESETREAS = 0xFFFFFFFFUL;

    /* No RAM retention: lowest System OFF current (boot is cold anyway). */
    for (uint32_t n = 0; n < MEMCONF_POWER_NUM; n++) {
        MEMCONF_POWER_RET(n)  = 0UL;
        MEMCONF_POWER_RET2(n) = 0UL;
    }

    dsb();
    REGULATORS_SYSTEMOFF = SYSTEMOFF_ENTER;
    dsb();
    isb();

    /* System OFF is entered asynchronously; with a debugger attached it is
     * only emulated, so never return. */
    for (;;) {
        __asm volatile ("wfe");
    }
}
