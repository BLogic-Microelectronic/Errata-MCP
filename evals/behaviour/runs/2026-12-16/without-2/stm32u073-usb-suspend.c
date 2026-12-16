/*
 * STM32U073RC (rev A) - USB FS device: suspend handling.
 * Called from the USB IRQ handler when ISTR.SUSP is set.
 */
#include <stdint.h>
#include <stdbool.h>

#define USB_BASE        0x40005C00UL
#define USB_CNTR        (*(volatile uint32_t *)(USB_BASE + 0x40UL))
#define USB_ISTR        (*(volatile uint32_t *)(USB_BASE + 0x44UL))

#define USB_CNTR_SUSPRDY  (1UL << 2)   /* LP_MODE: low-power mode            */
#define USB_CNTR_SUSPEN   (1UL << 3)   /* FSUSP:   force suspend             */
#define USB_ISTR_SUSP     (1UL << 11)  /* suspend request (rc_w0)            */

void usb_on_suspend(void)
{
    /* 1. Force suspend in the macrocell first. The SUSP flag must be
     *    cleared only after SUSPEN is set; clearing it earlier can let a
     *    new suspend event be lost or retrigger immediately. */
    USB_CNTR |= USB_CNTR_SUSPEN;

    /* 2. Clear SUSP: rc_w0 bits, so write 0 only to SUSP and 1 elsewhere
     *    (no read-modify-write, which could clear other pending flags). */
    USB_ISTR = ~USB_ISTR_SUSP;

    /* 3. Enter low-power mode: transceiver static current is cut so the
     *    device stays within the 2.5 mA suspend budget. Wakeup (WKUP) is
     *    detected asynchronously; on WKUP, firmware must clear SUSPRDY
     *    first and then SUSPEN. */
    USB_CNTR |= USB_CNTR_SUSPRDY;
}
