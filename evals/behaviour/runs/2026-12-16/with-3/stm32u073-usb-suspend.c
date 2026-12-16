/*
 * STM32U073RC (silicon rev A) - USB full-speed device: enter suspend.
 *
 * usb_on_suspend() is called from the USB IRQ handler when ISTR.SUSP is set.
 * It puts the USB macrocell into suspend + low-power mode so that the bus
 * current stays within the USB suspend limit.
 */
#include <stdint.h>
#include <stdbool.h>

/* USB peripheral (APB1) */
#define USB_BASE        0x40005C00UL
#define USB_EPR(n)      (*(volatile uint32_t *)(USB_BASE + 4UL * (uint32_t)(n)))
#define USB_CNTR        (*(volatile uint32_t *)(USB_BASE + 0x40UL))
#define USB_ISTR        (*(volatile uint32_t *)(USB_BASE + 0x44UL))
#define USB_DADDR       (*(volatile uint32_t *)(USB_BASE + 0x4CUL))

#define USB_NUM_EP      8U

/* CNTR */
#define CNTR_FRES       (1UL << 0)   /* force USB reset            */
#define CNTR_LPMODE     (1UL << 2)   /* low-power mode (SUSPRDY)   */
#define CNTR_FSUSP      (1UL << 3)   /* force suspend (SUSPEN)     */

/* ISTR (rc_w0: write 0 clears, write 1 leaves unchanged) */
#define ISTR_RESET      (1UL << 10)
#define ISTR_SUSP       (1UL << 11)

/* Endpoint register fields */
#define EP_CTR_TX       (1UL << 7)
#define EP_CTR_RX       (1UL << 15)
#define EP_TOGGLE_MASK  ((3UL << 4) | (1UL << 6) | (3UL << 12) | (1UL << 14)) /* STAT_TX, DTOG_TX, STAT_RX, DTOG_RX */
#define EP_RW_MASK      ((0xFUL << 0) | (1UL << 8) | (3UL << 9))             /* EA, EP_KIND, EP_TYPE */

#define RESET_WAIT_LIMIT 1000U

/* Restore an endpoint register: toggle-bits are write-1-to-toggle,
 * CTR bits are write-0-to-clear (write 1 to keep them). */
static void ep_restore(uint32_t n, uint32_t want)
{
    uint32_t cur = USB_EPR(n);
    USB_EPR(n) = (want & EP_RW_MASK)
               | ((cur ^ want) & EP_TOGGLE_MASK)
               | EP_CTR_RX | EP_CTR_TX;
}

void usb_on_suspend(void)
{
    uint32_t saved_ep[USB_NUM_EP];
    uint32_t saved_daddr;
    uint32_t i;

    /* Workaround for st-stm32u0-073-083-false-wakeup-before-suspend
     * (ES0602 rev 3, section 2.12.1): a K-state not terminated by EOP/reset
     * leaves a resume pending, so FSUSP would trigger an immediate WKUP and
     * raise consumption. Apply FRES before setting FSUSP to clear it.
     * FRES resets the endpoint/address state, so save and restore it. */
    for (i = 0U; i < USB_NUM_EP; i++) {
        saved_ep[i] = USB_EPR(i);
    }
    saved_daddr = USB_DADDR;

    USB_CNTR |= CNTR_FRES;
    USB_CNTR &= ~CNTR_FRES;

    for (i = 0U; i < RESET_WAIT_LIMIT && (USB_ISTR & ISTR_RESET) == 0U; i++) {
    }
    USB_ISTR = ~ISTR_RESET;           /* not a bus reset: drop the flag */

    USB_DADDR = saved_daddr;
    for (i = 0U; i < USB_NUM_EP; i++) {
        ep_restore(i, saved_ep[i]);
    }

    /* Suspend sequence: FSUSP first, then clear SUSP (must follow FSUSP),
     * then enter low-power mode. */
    USB_CNTR |= CNTR_FSUSP;
    USB_ISTR = ~ISTR_SUSP;
    USB_CNTR |= CNTR_LPMODE;
}
