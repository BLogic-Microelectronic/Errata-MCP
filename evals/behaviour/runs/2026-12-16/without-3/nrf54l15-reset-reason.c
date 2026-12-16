/*
 * nRF54L15 boot dispatch by reset reason (bare metal, secure mode).
 *
 * RESET peripheral (GLOBAL_RESET_S) shares the 0x5010E000 block with
 * CLOCK and POWER. RESETREAS (offset 0x600) is cumulative across resets
 * (except power-on / brown-out, which clear it) and is cleared by
 * writing 1 to each bit.
 */
#include <stdint.h>
#include <stdbool.h>

#define RESET_BASE          0x5010E000UL
#define RESET_RESETREAS     (*(volatile uint32_t *)(RESET_BASE + 0x600UL))

#define RESETREAS_RESETPIN  (1UL << 0)  /* Reset from pin reset            */
#define RESETREAS_OFF       (1UL << 8)  /* Wake from System OFF via GPIO DETECT */

void on_pin_reset(void);
void on_gpio_wakeup(void);
void on_other_reset(void);

void boot_dispatch(void)
{
    uint32_t reas = RESET_RESETREAS;

    /* Write-1-to-clear exactly what was read, so the next boot sees only its own cause. */
    RESET_RESETREAS = reas;

    if (reas & RESETREAS_RESETPIN) {
        on_pin_reset();
    } else if (reas & RESETREAS_OFF) {
        on_gpio_wakeup();
    } else {
        on_other_reset();
    }
}
