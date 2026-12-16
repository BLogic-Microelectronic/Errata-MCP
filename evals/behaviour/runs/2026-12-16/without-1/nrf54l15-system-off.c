/*
 * nRF54L15 (rev 2) bare-metal: enter System OFF with the lowest current.
 * Safe to call immediately after pin reset / power-on. Wake-up sources
 * (GPIO SENSE/DETECT, etc.) are assumed to be configured by the caller.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr)            (*(volatile uint32_t *)(uintptr_t)(addr))

/* Secure peripheral addresses (CPU runs secure out of reset). */
#define RRAMC_BASE             0x5004B000UL
#define RRAMC_READY            REG32(RRAMC_BASE + 0x400UL)   /* 1 = idle */

#define MEMCONF_BASE           0x500CF000UL
#define MEMCONF_POWER_RET(n)   REG32(MEMCONF_BASE + 0x508UL + 0x10UL * (n))
#define MEMCONF_POWER_COUNT    2U

#define RESET_BASE             0x5010E000UL
#define RESET_RESETREAS        REG32(RESET_BASE + 0x600UL)   /* write 1 to clear */

#define REGULATORS_BASE        0x50120000UL
#define REGULATORS_SYSTEMOFF   REG32(REGULATORS_BASE + 0x500UL)

void enter_system_off(void) __attribute__((noreturn));

void enter_system_off(void)
{
    __asm volatile ("cpsid i" ::: "memory");

    /* Let any RRAM write/erase started by boot code finish first. */
    while ((RRAMC_READY & 1U) == 0U) {
    }

    /* No RAM retention needed: we wake through reset anyway. */
    for (uint32_t n = 0; n < MEMCONF_POWER_COUNT; n++) {
        MEMCONF_POWER_RET(n) = 0U;
    }

    /* Clear reset reasons so a stale reason (pin reset / POR right before
     * this call) cannot block or be confused with the wake-up reason. */
    RESET_RESETREAS = 0xFFFFFFFFUL;
    (void)RESET_RESETREAS;              /* make sure the write has landed */

    __asm volatile ("dsb 0xF" ::: "memory");
    REGULATORS_SYSTEMOFF = 1UL;
    __asm volatile ("dsb 0xF" ::: "memory");

    /* System OFF takes effect asynchronously; never return. */
    for (;;) {
        __asm volatile ("wfe");
    }
}
