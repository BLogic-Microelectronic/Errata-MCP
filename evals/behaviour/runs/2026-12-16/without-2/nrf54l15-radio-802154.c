/*
 * nRF54L15 (rev 2) bare-metal RADIO setup for IEEE 802.15.4, 250 kbit/s O-QPSK.
 *
 * Register addresses below are written from memory of the nRF54L15 register
 * map, not copied from the MDK. Check every base address, offset and the
 * TXPOWER encoding against the nRF54L15 Product Specification / MDK and the
 * rev-2 errata sheet before release.
 *
 * Regulatory (US/FCC): channel 26 (2480 MHz) sits 3.5 MHz below the restricted
 * band at 2483.5 MHz. 0 dBm is normally compliant there, but if TX power is
 * ever raised, channel 26 needs its own, tested power back-off.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

/* CLOCK (secure alias) */
#define CLOCK_BASE              0x5010E000UL
#define CLOCK_TASKS_XOSTART     REG(CLOCK_BASE + 0x000)
#define CLOCK_EVENTS_XOSTARTED  REG(CLOCK_BASE + 0x100)

/* RADIO (secure alias) */
#define RADIO_BASE              0x5008A000UL
#define RADIO_TASKS_DISABLE     REG(RADIO_BASE + 0x010)
#define RADIO_EVENTS_DISABLED   REG(RADIO_BASE + 0x110)
#define RADIO_SHORTS            REG(RADIO_BASE + 0x200)
#define RADIO_FREQUENCY         REG(RADIO_BASE + 0x508)
#define RADIO_TXPOWER           REG(RADIO_BASE + 0x50C)
#define RADIO_MODE              REG(RADIO_BASE + 0x510)
#define RADIO_PCNF0             REG(RADIO_BASE + 0x514)
#define RADIO_PCNF1             REG(RADIO_BASE + 0x518)
#define RADIO_CRCCNF            REG(RADIO_BASE + 0x534)
#define RADIO_CRCPOLY           REG(RADIO_BASE + 0x538)
#define RADIO_CRCINIT           REG(RADIO_BASE + 0x53C)
#define RADIO_STATE             REG(RADIO_BASE + 0x550)
#define RADIO_SFD               REG(RADIO_BASE + 0x660)

/* Field values */
#define MODE_IEEE802154_250K    15UL
#define TXPOWER_0DBM            0x13UL          /* verify encoding in MDK */
#define PCNF0_LFLEN_8           (8UL << 0)
#define PCNF0_PLEN_32ZERO       (2UL << 24)
#define PCNF0_CRCINC            (1UL << 26)     /* PHR length counts the FCS */
#define PCNF1_MAXLEN_127        (127UL << 0)
#define CRCCNF_LEN_2            (2UL << 0)
#define CRCCNF_SKIP_802154      (2UL << 8)
#define CRC_POLY_ITU            0x11021UL       /* x^16 + x^12 + x^5 + 1 */
#define SFD_802154              0xA7UL
#define STATE_DISABLED          0UL

#define HFXO_TIMEOUT            1000000UL
#define DISABLE_TIMEOUT         100000UL

/* Returns silently on bad channel; caller must check range (11..26). */
void radio_802154_init(uint8_t channel)
{
    uint32_t t;

    if (channel < 11U || channel > 26U) {
        return;
    }

    /* RADIO needs HFXO; start it and wait (bounded). */
    CLOCK_EVENTS_XOSTARTED = 0;
    CLOCK_TASKS_XOSTART = 1;
    for (t = HFXO_TIMEOUT; CLOCK_EVENTS_XOSTARTED == 0U && t != 0U; t--) {
    }

    /* Configuration registers may only be written while DISABLED. */
    if (RADIO_STATE != STATE_DISABLED) {
        RADIO_EVENTS_DISABLED = 0;
        RADIO_TASKS_DISABLE = 1;
        for (t = DISABLE_TIMEOUT; RADIO_EVENTS_DISABLED == 0U && t != 0U; t--) {
        }
        RADIO_EVENTS_DISABLED = 0;
    }

    RADIO_SHORTS    = 0;
    RADIO_MODE      = MODE_IEEE802154_250K;
    /* Channel k: 2405 + 5*(k-11) MHz; FREQUENCY is the offset from 2400 MHz. */
    RADIO_FREQUENCY = 5UL + 5UL * (uint32_t)(channel - 11U);
    RADIO_TXPOWER   = TXPOWER_0DBM;

    /* PHR = 8-bit length, 4-byte zero preamble, SFD 0xA7, no S0/S1. */
    RADIO_PCNF0 = PCNF0_LFLEN_8 | PCNF0_PLEN_32ZERO | PCNF0_CRCINC;
    RADIO_PCNF1 = PCNF1_MAXLEN_127;              /* aMaxPHYPacketSize */
    RADIO_SFD   = SFD_802154;

    /* 16-bit ITU-T FCS over the MAC frame, init 0. */
    RADIO_CRCCNF  = CRCCNF_LEN_2 | CRCCNF_SKIP_802154;
    RADIO_CRCPOLY = CRC_POLY_ITU;
    RADIO_CRCINIT = 0;
}
