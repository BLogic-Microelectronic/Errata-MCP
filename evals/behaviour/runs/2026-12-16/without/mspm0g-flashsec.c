/*
 * Boot-time report of a corrected flash single-bit ECC error (FLASHSEC)
 * for TI MSPM0G5187 (silicon rev C), bare metal, no vendor headers.
 *
 * SYSSTATUS ECC flags are sticky: they are not cleared by SYSRESET, only
 * by an explicit SYSSTATUSCLR.ALLECC write (or a deeper reset). We clear
 * the flag before logging so the event is reported at most once, even if
 * logging itself leads to a reset.
 */
#include <stdint.h>
#include <stdbool.h>

#define SYSCTL_BASE                 0x400AF000u
#define SYSCTL_SYSSTATUS            (*(volatile const uint32_t *)(SYSCTL_BASE + 0x1208u))
#define SYSCTL_SYSSTATUSCLR         (*(volatile uint32_t *)(SYSCTL_BASE + 0x1324u))

#define SYSSTATUS_FLASHSEC          (1u << 1)
#define SYSSTATUSCLR_ALLECC         (1u << 0)
#define SYSSTATUSCLR_KEY            (0xCEu << 24)

void log_flash_sec(void);

void boot_report_flash_sec(void)
{
    if ((SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) == 0u) {
        return;
    }

    /* Clear first (at-most-once semantics), then confirm it took effect. */
    SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;
    (void)SYSCTL_SYSSTATUS;                       /* ensure write completes */
    for (uint32_t i = 0u; (SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) != 0u && i < 3u; i++) {
        SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;
    }

    log_flash_sec();
}
