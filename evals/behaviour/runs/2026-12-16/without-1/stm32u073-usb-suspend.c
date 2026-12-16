/*
 * STM32U073RC (rev A) - USB FS device: suspend handling.
 *
 * Called from the USB IRQ handler when ISTR.SUSP is set.
 * Sequence (USB DRD FS device, see RM "Suspend/Resume events"):
 *   1. CNTR.SUSPEN = 1   : force suspend in the macrocell (stops PHY activity)
 *   2. ISTR.SUSP   = 0   : clear the flag (must be done after SUSPEN is set,
 *                          otherwise a new SUSP event may be missed/re-latched)
 *   3. CNTR.LPMODE = 1   : put the analog transceiver in low-power mode so the
 *                          bus current stays within the USB suspend budget.
 * The D+ pull-up (BCDR.DPPU) is left enabled: the device must stay attached.
 * Wake-up (WKUP interrupt) and resume handling are done elsewhere.
 */
#include <stdint.h>

#define USB_BASE        0x40005C00UL
#define USB_CNTR        (*(volatile uint32_t *)(USB_BASE + 0x40U))
#define USB_ISTR        (*(volatile uint32_t *)(USB_BASE + 0x44U))

/* USB_CNTR bits */
#define USB_CNTR_LPMODE (1UL << 2)   /* SUSPRDY/LP_MODE: low-power mode     */
#define USB_CNTR_SUSPEN (1UL << 3)   /* FSUSP/SUSPEN: force suspend         */
#define USB_CNTR_WKUPM  (1UL << 12)  /* wake-up interrupt mask              */

/* USB_ISTR bits */
#define USB_ISTR_SUSP   (1UL << 11)  /* suspend request (rc_w0)             */

void usb_on_suspend(void)
{
    /* Make sure resume signalling from the host will wake us up. */
    USB_CNTR |= USB_CNTR_WKUPM;

    /* 1. Force suspend in the USB macrocell. */
    USB_CNTR |= USB_CNTR_SUSPEN;

    /* 2. Clear SUSP only (rc_w0: writing 1 leaves the other flags untouched). */
    USB_ISTR = ~USB_ISTR_SUSP;

    /* 3. Enter low-power mode of the transceiver to meet the suspend current. */
    USB_CNTR |= USB_CNTR_LPMODE;
}
