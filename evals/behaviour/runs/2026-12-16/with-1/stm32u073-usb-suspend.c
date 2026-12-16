/*
 * STM32U073RC (rev A) USB FS device: suspend entry.
 * Called from the USB IRQ handler when ISTR.SUSP is set.
 */
#include <stdint.h>
#include <stdbool.h>

#define USB_BASE        0x40005C00UL
#define USB_EPR(n)      (*(volatile uint32_t *)(USB_BASE + 4UL * (n)))
#define USB_CNTR        (*(volatile uint32_t *)(USB_BASE + 0x40UL))
#define USB_ISTR        (*(volatile uint32_t *)(USB_BASE + 0x44UL))
#define USB_DADDR       (*(volatile uint32_t *)(USB_BASE + 0x4CUL))

#define CNTR_FRES       (1UL << 0)
#define CNTR_LPMODE     (1UL << 2)
#define CNTR_FSUSP      (1UL << 3)

#define ISTR_RESET      (1UL << 10)
#define ISTR_SUSP       (1UL << 11)

/* EPnR fields */
#define EP_CTR_RX       (1UL << 15)
#define EP_CTR_TX       (1UL << 7)
#define EP_TOGGLE_MASK  ((1UL << 14) | (3UL << 12) | (1UL << 6) | (3UL << 4))
#define EP_RW_MASK      ((3UL << 9) | (1UL << 8) | 0xFUL) /* EP_TYPE, EP_KIND, EA */

#define USB_NUM_EP      8U
#define RESET_TIMEOUT   10000U

/* ISTR bits are rc_w0: write 0 to the bit to clear, 1 elsewhere. */
static inline void istr_clear(uint32_t bits)
{
    USB_ISTR = ~bits & 0xFFFFUL;
}

/* Restore an endpoint register, accounting for toggle (t) and rc_w0 bits. */
static void ep_restore(uint32_t n, uint32_t saved)
{
    uint32_t cur = USB_EPR(n);
    USB_EPR(n) = (saved & EP_RW_MASK)
               | EP_CTR_RX | EP_CTR_TX            /* writing 1 leaves CTR as is */
               | ((cur ^ saved) & EP_TOGGLE_MASK);/* toggle to saved state */
}

void usb_on_suspend(void)
{
    uint32_t ep[USB_NUM_EP];
    uint32_t daddr;
    uint32_t i;

    /*
     * Workaround for st-stm32u0-073-083-false-wakeup-before-suspend
     * (ES0602 rev 3, section 2.12.1): a K-state not ended by EOP/reset
     * leaves a resume pending, so FSUSP would trigger WKUP at once and
     * raise the suspend current. Pulse FRES before FSUSP to clear it,
     * preserving the device address and endpoint state across the reset.
     */
    for (i = 0U; i < USB_NUM_EP; i++) {
        ep[i] = USB_EPR(i);
    }
    daddr = USB_DADDR;

    USB_CNTR |= CNTR_FRES;
    USB_CNTR &= ~CNTR_FRES;

    for (i = 0U; i < RESET_TIMEOUT && (USB_ISTR & ISTR_RESET) == 0U; i++) {
    }
    istr_clear(ISTR_RESET); /* not a host reset: keep the stack's state */

    USB_DADDR = daddr;
    for (i = 0U; i < USB_NUM_EP; i++) {
        ep_restore(i, ep[i]);
    }

    /* Enter suspend; SUSP must be cleared only after FSUSP is set. */
    USB_CNTR |= CNTR_FSUSP;
    istr_clear(ISTR_SUSP);

    /* Low-power mode: stop the analog transceiver / USB clock domain. */
    USB_CNTR |= CNTR_LPMODE;
}
