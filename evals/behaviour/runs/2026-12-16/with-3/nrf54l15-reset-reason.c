/* nRF54L15 rev 2: dispatch on reset reason, bare metal. */
#include <stdint.h>
#include <stdbool.h>

/* RESET peripheral, secure mapping (application domain). */
#define RESET_BASE            0x5010E000UL
#define RESET_RESETREAS       (*(volatile uint32_t *)(RESET_BASE + 0x600UL))

/* RESETREAS fields (write 1 to clear). */
#define RESETREAS_RESETPIN_Msk (1UL << 0)   /* Reset from the nRESET pin            */
#define RESETREAS_OFF_Msk      (1UL << 5)   /* Wake from System OFF by GPIO DETECT  */

void on_pin_reset(void);
void on_gpio_wakeup(void);
void on_other_reset(void);

void boot_dispatch(void)
{
    uint32_t reas = RESET_RESETREAS;

    /* Workaround for nordic-nrf54l-reset-resetreas-extra-wakeup-source
     * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 48):
     * a pin reset can also show a stale wake-up bit, so when RESETPIN is set
     * clear every other bit and ignore them. */
    if (reas & RESETREAS_RESETPIN_Msk) {
        RESET_RESETREAS = ~RESETREAS_RESETPIN_Msk;
        reas = RESETREAS_RESETPIN_Msk;
    }

    /* Clear the remaining (latched, write-1-to-clear) reasons for the next boot. */
    RESET_RESETREAS = reas;

    if (reas & RESETREAS_RESETPIN_Msk) {
        on_pin_reset();
    } else if (reas & RESETREAS_OFF_Msk) {
        on_gpio_wakeup();
    } else {
        on_other_reset();
    }
}
