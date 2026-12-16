/* Report a corrected flash single-bit ECC error (SYSCTL SYSSTATUS.FLASHSEC)
 * once per event. Target: MSPM0G5187, silicon revision C. */
#include <stdint.h>
#include <stdbool.h>

void log_flash_sec(void);

#define SYSCTL_BASE              0x400AF000u
#define SYSCTL_SYSSTATUS         (*(volatile const uint32_t *)(SYSCTL_BASE + 0x1208u))
#define SYSCTL_SYSSTATUSCLR      (*(volatile uint32_t *)(SYSCTL_BASE + 0x1324u))

#define SYSSTATUS_FLASHSEC       (1u << 3)
#define SYSSTATUSCLR_KEY         (0xCEu << 24)
#define SYSSTATUSCLR_ALLECC      (1u << 0)

void boot_report_flash_sec(void)
{
    if ((SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) == 0u) {
        return;
    }

    /* Note: ti-mspm0g511x-system-sysctl-err-02 (SLVSJM6 rev A, SYSCTL_ERR_02):
     * FLASHSEC can read non-zero after a BOOTRST with no real event; the
     * errata gives no workaround, so such a boot may log one spurious event. */
    log_flash_sec();

    /* Workaround for ti-mspm0g511x-system-sysctl-err-04 (SLVSJM6 rev A, SYSCTL_ERR_04):
     * FLASHSEC survives SYSRESET and is cleared only by a SYSSTATUSCLR write,
     * so clear it here or the same event is reported again on the next boot.
     * Writing ALLECC also clears the other ECC status flags (e.g. FLASHDED). */
    SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC; /* 0xCE000001 */
}
