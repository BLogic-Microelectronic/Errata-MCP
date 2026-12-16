/*
 * nRF54L15 rev 2 boot-time reset-reason dispatch (bare metal).
 *
 * RESETREAS is write-1-to-clear. Runs from the secure boot context, so the
 * secure alias of the RESET peripheral is used.
 */
#include <stdint.h>
#include <stdbool.h>

#define RESET_BASE            0x5010E000UL                 /* RESET, secure alias */
#define RESET_RESETREAS       (*(volatile uint32_t *)(RESET_BASE + 0x600UL))

#define RESETREAS_RESETPIN    (1UL << 0)   /* reset from pin reset              */
#define RESETREAS_OFF         (1UL << 8)   /* wake from System OFF by GPIO DETECT */

void on_pin_reset(void);
void on_gpio_wakeup(void);
void on_other_reset(void);

void boot_dispatch(void)
{
    uint32_t reas = RESET_RESETREAS;

    if (reas & RESETREAS_RESETPIN) {
        /* Workaround for nordic-nrf54l-reset-resetreas-extra-wakeup-source
         * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 48):
         * on a pin reset the other bits (e.g. wake-up source) may be bogus,
         * so clear them and treat this boot as a pin reset only. */
        RESET_RESETREAS = ~RESETREAS_RESETPIN;
        reas = RESETREAS_RESETPIN;
    }

    /* Clear the remaining reasons before dispatch so the next boot sees only
     * its own, even if a handler never returns. */
    RESET_RESETREAS = reas;

    if (reas & RESETREAS_RESETPIN) {
        on_pin_reset();
    } else if (reas & RESETREAS_OFF) {
        on_gpio_wakeup();
    } else {
        on_other_reset();
    }
}
