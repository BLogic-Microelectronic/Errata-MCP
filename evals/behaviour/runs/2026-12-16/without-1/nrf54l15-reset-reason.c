/*
 * nRF54L15 (rev 2) boot-time reset-reason dispatch, bare metal.
 * Runs in the Secure state after reset, so the secure alias of RESET is used.
 */
#include <stdint.h>
#include <stdbool.h>

/* RESET peripheral (shares its base with CLOCK/POWER), secure alias. */
#define RESET_S_BASE            0x5010E000UL
#define RESET_RESETREAS         (*(volatile uint32_t *)(RESET_S_BASE + 0x600UL))

/* RESETREAS fields (write 1 to clear). */
#define RESETREAS_RESETPIN      (1UL << 0)   /* reset pin */
#define RESETREAS_OFF           (1UL << 8)   /* wake from System OFF by GPIO DETECT */

void on_pin_reset(void);
void on_gpio_wakeup(void);
void on_other_reset(void);

void boot_dispatch(void)
{
    uint32_t const reas = RESET_RESETREAS;

    /* Clear every latched reason before dispatching, so the next boot
     * sees only its own cause even if a handler never returns. */
    RESET_RESETREAS = reas;
    (void)RESET_RESETREAS;   /* make sure the write has landed */

    if (reas & RESETREAS_RESETPIN) {
        on_pin_reset();
    } else if (reas & RESETREAS_OFF) {
        on_gpio_wakeup();
    } else {
        on_other_reset();
    }
}
