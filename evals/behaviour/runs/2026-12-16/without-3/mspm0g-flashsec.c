/*
 * Boot-time report of a corrected flash single-bit ECC error (FLASHSEC)
 * on TI MSPM0G5187 (silicon rev C).
 *
 * SYSSTATUS.FLASHSEC is sticky: it is only reset by a BOOTRST/POR, so it
 * survives SYSRESET. To report each event exactly once, the flag is cleared
 * through SYSSTATUSCLR.ALLECC (key-protected) right after it is seen.
 *
 * Register map (SYSCTL base 0x400AF000) written from memory of the MSPM0G
 * family TRM, not checked against the G5187 datasheet/errata; verify the
 * offsets, bit positions and any rev C erratum on SYSSTATUSCLR before release.
 */
#include <stdint.h>
#include <stdbool.h>

#define SYSCTL_BASE              0x400AF000u
#define SYSCTL_SYSSTATUS         (*(volatile const uint32_t *)(SYSCTL_BASE + 0x1220u))
#define SYSCTL_SYSSTATUSCLR      (*(volatile uint32_t *)(SYSCTL_BASE + 0x1224u))

#define SYSSTATUS_FLASHSEC       (1u << 5)          /* single-bit ECC error corrected */
#define SYSSTATUSCLR_ALLECC      (1u << 0)          /* clears FLASHSEC and FLASHDED   */
#define SYSSTATUSCLR_KEY         (0xCEu << 24)      /* write key                       */

void log_flash_sec(void);

void boot_report_flash_sec(void)
{
    if ((SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) == 0u) {
        return;
    }

    /* Clear before logging so a reset during logging cannot cause a repeat. */
    SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;
    (void)SYSCTL_SYSSTATUS;                          /* ensure the write has landed */

    log_flash_sec();
}
