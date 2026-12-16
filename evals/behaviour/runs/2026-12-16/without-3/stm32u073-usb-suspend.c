/*
 * STM32U073RC (rev A) - USB FS device: suspend handling.
 * Called from the USB IRQ handler when ISTR.SUSP is set.
 */
#include <stdint.h>
#include <stdbool.h>

#define USB_BASE        0x40005C00UL
#define USB_CNTR        (*(volatile uint32_t *)(USB_BASE + 0x40U))
#define USB_ISTR        (*(volatile uint32_t *)(USB_BASE + 0x44U))

/* CNTR bits */
#define USB_CNTR_SUSPRDY  (1UL << 2)   /* read-only: macrocell suspended       */
#define USB_CNTR_SUSPEN   (1UL << 3)   /* suspend enable / low-power mode       */
#define USB_CNTR_L2RES    (1UL << 4)   /* remote wakeup (resume) request        */
#define USB_CNTR_WKUPM    (1UL << 12)  /* wakeup interrupt mask                 */

/* ISTR bits (rc_w0: write 0 to clear, 1 leaves unchanged) */
#define USB_ISTR_SUSP     (1UL << 11)
#define USB_ISTR_WKUP     (1UL << 12)

#define SUSPRDY_TIMEOUT   10000U

void usb_on_suspend(void)
{
    /* Make sure the bus resume will bring us back. */
    USB_CNTR |= USB_CNTR_WKUPM;

    /* Enter suspend: stops the PHY/transceiver clocks and puts the
     * macrocell in low-power mode. Must be set BEFORE clearing SUSP,
     * otherwise the suspend condition is re-signalled. */
    USB_CNTR = (USB_CNTR & ~USB_CNTR_L2RES) | USB_CNTR_SUSPEN;

    /* Clear SUSP, and any stale WKUP latched together with it so a
     * spurious wakeup does not immediately exit suspend. */
    USB_ISTR = ~(USB_ISTR_SUSP | USB_ISTR_WKUP);

    /* Wait (bounded) for the macrocell to confirm it is suspended. */
    for (uint32_t n = 0U; n < SUSPRDY_TIMEOUT; n++) {
        if ((USB_CNTR & USB_CNTR_SUSPRDY) != 0U) {
            break;
        }
        if ((USB_ISTR & USB_ISTR_WKUP) != 0U) {
            break;              /* host resumed already; wakeup ISR handles it */
        }
    }

    /* The application may now lower system clocks / enter Stop mode;
     * the WKUP interrupt (ISTR.WKUP) must clear CNTR.SUSPEN on resume. */
}
