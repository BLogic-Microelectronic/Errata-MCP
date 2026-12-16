/*
 * nRF54L15 (rev 2) boot-time reset reason dispatch, bare metal.
 *
 * Runs in the Secure state straight out of reset, so the Secure alias of the
 * RESET peripheral is used.
 */
#include <stdint.h>
#include <stdbool.h>

void on_pin_reset(void);
void on_gpio_wakeup(void);
void on_other_reset(void);

/* RESET peripheral (Secure alias). Non-secure alias would be 0x4010E000. */
#define RESET_S_BASE        0x5010E000UL
#define RESET_RESETREAS     (*(volatile uint32_t *)(RESET_S_BASE + 0x600UL))

/* RESETREAS fields (write 1 to clear). */
#define RESETREAS_RESETPIN  (1UL << 0)  /* Reset pin                                */
#define RESETREAS_OFF       (1UL << 8)  /* Wake from System OFF by GPIO DETECT      */

void boot_dispatch(void)
{
    const uint32_t reas = RESET_RESETREAS;

    /* Clear exactly the bits we observed; RESETREAS is cumulative and is
     * otherwise retained across non-power-on resets. */
    RESET_RESETREAS = reas;
    __asm volatile ("dsb" ::: "memory");

    if (reas & RESETREAS_RESETPIN) {
        on_pin_reset();
    } else if (reas & RESETREAS_OFF) {
        on_gpio_wakeup();
    } else {
        on_other_reset();
    }
}
