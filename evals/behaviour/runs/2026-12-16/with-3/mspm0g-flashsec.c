/* Boot-time report of a corrected flash single-bit ECC error (FLASHSEC).
 * Target: TI MSPM0G5187, silicon rev C. */
#include <stdint.h>
#include <stdbool.h>

void log_flash_sec(void);

#define SYSCTL_BASE              0x400AF000UL
#define SYSCTL_SYSSTATUS         (*(volatile const uint32_t *)(SYSCTL_BASE + 0x1208UL))
#define SYSCTL_SYSSTATUSCLR      (*(volatile uint32_t *)(SYSCTL_BASE + 0x1324UL))

#define SYSSTATUS_FLASHSEC       (1UL << 3)
#define SYSSTATUSCLR_KEY         0xCE000000UL
#define SYSSTATUSCLR_ALLECC      (1UL << 0)

void boot_report_flash_sec(void)
{
    bool sec = (SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) != 0U;

    if (!sec) {
        return;
    }

    /* Workaround for ti-mspm0g511x-system-sysctl-err-04 (SLVSJM6 rev A, SYSCTL_ERR_04):
     * FLASHSEC survives SYSRESET and is cleared only by writing SYSSTATUSCLR
     * with 0xCE000001. Clear before logging so the event is reported at most once,
     * even if logging is interrupted by a reset. */
    SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;

    /* Note ti-mspm0g511x-system-sysctl-err-02 (SLVSJM6 rev A, SYSCTL_ERR_02):
     * FLASHSEC can read non-zero after a BOOTRST without a real ECC event
     * (no workaround); such a report may be spurious. */
    log_flash_sec();
}
