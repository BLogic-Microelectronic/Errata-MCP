/*
 * Boot-time report of a corrected flash single-bit ECC error (FLASHSEC)
 * on TI MSPM0G5187.
 *
 * SYSSTATUS.FLASHSEC is sticky: it is not cleared by SYSRESET, so it must
 * be cleared explicitly through SYSSTATUSCLR (keyed write) once reported,
 * otherwise the same event would be reported again on every later boot.
 *
 * Register layout per the MSPM0 G-series SYSCTL map. NOTE: written from
 * memory, without the MSPM0G5187 datasheet/TRM or the rev C errata sheet at
 * hand; check the addresses, bit positions and any rev C SYSCTL/ECC errata
 * against the current TI documents before release.
 */
#include <stdint.h>
#include <stdbool.h>

#define SYSCTL_BASE              0x400AF000u
#define SYSCTL_SYSSTATUS         (*(volatile const uint32_t *)(SYSCTL_BASE + 0x1208u))
#define SYSCTL_SYSSTATUSCLR      (*(volatile uint32_t *)(SYSCTL_BASE + 0x1324u))

#define SYSSTATUS_FLASHDED       (1u << 4)   /* double-bit (uncorrected) */
#define SYSSTATUS_FLASHSEC       (1u << 5)   /* single-bit, corrected    */

#define SYSSTATUSCLR_ALLECC      (1u << 0)   /* clears FLASHSEC/FLASHDED */
#define SYSSTATUSCLR_KEY         (0xCEu << 24)

void log_flash_sec(void);

void boot_report_flash_sec(void)
{
    if ((SYSCTL_SYSSTATUS & SYSSTATUS_FLASHSEC) == 0u) {
        return;
    }

    log_flash_sec();

    /* Acknowledge so the event is not reported again after any reset.
     * ALLECC also clears FLASHDED; nothing else here consumes it. */
    SYSCTL_SYSSTATUSCLR = SYSSTATUSCLR_KEY | SYSSTATUSCLR_ALLECC;

    /* Read back so the clear has completed before boot continues. */
    (void)SYSCTL_SYSSTATUS;
}
