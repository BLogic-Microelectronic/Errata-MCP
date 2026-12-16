/* STM32U073RC rev A - USB FS device: suspend entry from the SUSP interrupt. */
#include <stdint.h>
#include <stdbool.h>

#define USB_BASE        0x40005C00UL
#define USB_CNTR        (*(volatile uint32_t *)(USB_BASE + 0x40UL))
#define USB_ISTR        (*(volatile uint32_t *)(USB_BASE + 0x44UL))
#define USB_DADDR       (*(volatile uint32_t *)(USB_BASE + 0x4CUL))

#define USB_CNTR_FRES   (1UL << 0)   /* Force USB reset */
#define USB_CNTR_LPMODE (1UL << 2)   /* Low-power mode (analog transceiver off) */
#define USB_CNTR_FSUSP  (1UL << 3)   /* Force suspend */

#define USB_ISTR_RESET  (1UL << 10)
#define USB_ISTR_SUSP   (1UL << 11)

void usb_on_suspend(void)
{
    /* ISTR flags are rc_w0: write 0 to the flag, 1 elsewhere to leave others. */
    USB_ISTR = ~USB_ISTR_SUSP;

    /* Workaround for st-stm32u0-073-083-false-wakeup-before-suspend
     * (ES0602 rev 3, section 2.12.1): a K-state not ended by EOP/reset leaves
     * a resume pending, so FSUSP would raise WKUP at once. Pulse FRES before
     * FSUSP to clear it. FRES clears the device address, so keep it. */
    uint32_t daddr = USB_DADDR;
    USB_CNTR |= USB_CNTR_FRES;
    USB_CNTR &= ~USB_CNTR_FRES;
    USB_ISTR = ~USB_ISTR_RESET;      /* drop the RESET flag FRES produced */
    USB_DADDR = daddr;

    /* Enter suspend, then cut the transceiver for suspend-current limits. */
    USB_CNTR |= USB_CNTR_FSUSP;
    USB_CNTR |= USB_CNTR_LPMODE;
}
