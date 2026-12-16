/* nRF54L15 rev 2: reset-reason dispatch, bare metal. */
#include <stdint.h>
#include <stdbool.h>

/* RESET peripheral, secure mapping (code runs secure out of reset). */
#define RESET_BASE          0x5010E000UL
#define RESET_RESETREAS     (*(volatile uint32_t *)(RESET_BASE + 0x600UL))

/* RESETREAS fields (write 1 to clear). */
#define RESETREAS_RESETPIN  (1UL << 0)   /* Reset from pin reset            */
#define RESETREAS_OFF       (1UL << 7)   /* Wake from System OFF by GPIO DETECT */

void on_pin_reset(void);
void on_gpio_wakeup(void);
void on_other_reset(void);

void boot_dispatch(void)
{
    uint32_t reas = RESET_RESETREAS;

    /* Workaround for nordic-nrf54l-reset-resetreas-extra-wakeup-source
     * (nRF54L15-Rev2-Errata rev v1.1 (2026-05-12), section Anomaly 48):
     * a wake-up source active during reset can set a spurious wake-up bit.
     * When RESETPIN is set, ignore and clear all other reset reason bits. */
    if (reas & RESETREAS_RESETPIN) {
        RESET_RESETREAS = ~RESETREAS_RESETPIN;
        reas = RESETREAS_RESETPIN;
    }

    /* Clear the reasons we saw so the next boot sees only its own. */
    RESET_RESETREAS = reas;

    if (reas & RESETREAS_RESETPIN) {
        on_pin_reset();
    } else if (reas & RESETREAS_OFF) {
        on_gpio_wakeup();
    } else {
        on_other_reset();
    }
}
