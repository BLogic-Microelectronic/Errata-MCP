/*
 * MSPM0G5187 (silicon rev C): report a corrected flash single-bit ECC error
 * (SYSCTL SYSSTATUS.FLASHSEC) once per event.
 */
#include <stdint.h>
#include <stdbool.h>

void log_flash_sec(void);

#define SYSCTL_BASE              0x400AF000u
#define SYSCTL_SYSSTATUS         (*(volatile const uint32_t *)(SYSCTL_BASE + 0x1208u))
#define SYSCTL_SYSSTATUSCLR      (*(volatile uint32_t *)(SYSCTL_BASE + 0x1324u))

#define SYSSTATUS_FLASHSEC       (1u << 9)
#define SYSSTATUSCLR_KEY         (0xCEu << 24)
#define SYSSTATUSCLR_ALLECC      (1u << 0)   /* clears FLASHSEC and FLASHDED */

void boot_report_flash_sec(void)
{
    if ((SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) == 0u) {
        return;
    }

    /*
     * Workaround for ti-mspm0g511x-system-sysctl-err-04
     * (SLVSJM6 rev A (2026-09), section SYSCTL_ERR_04):
     * FLASHSEC survives a SYSRESET and is cleared only by a SYSSTATUSCLR
     * write, so clear it explicitly or every later boot would report it again.
     * Clear before logging so a fault/reset inside the logger cannot cause a
     * duplicate report.
     */
    SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;

    /*
     * Note ti-mspm0g511x-system-sysctl-err-02 (SLVSJM6 rev A, SYSCTL_ERR_02):
     * after a BOOTRST, FLASHSEC can read non-zero without a real ECC event
     * (no workaround). Callers that need to filter it must check RSTCAUSE
     * themselves (it is read-to-clear, so it is not read here).
     */
    log_flash_sec();
}
