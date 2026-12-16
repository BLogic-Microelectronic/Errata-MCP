/*
 * nRF54L15 (rev 2) RADIO: IEEE 802.15.4 250 kbit/s O-QPSK init, bare metal.
 *
 * Register map written from memory of the nRF54L15 product specification.
 * All offsets live in the block below: check them against the PS register
 * table (RADIO, CLOCK) of the exact document revision before release.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(base, off)          (*(volatile uint32_t *)((uintptr_t)(base) + (off)))

/* Secure aliases (non-secure: clear bit 28, e.g. 0x4008A000). */
#define CLOCK_BASE              0x5010E000UL
#define RADIO_BASE              0x5008A000UL

#define CLOCK_TASKS_XOSTART     REG(CLOCK_BASE, 0x000)
#define CLOCK_EVENTS_XOSTARTED  REG(CLOCK_BASE, 0x100)

#define RADIO_TASKS_DISABLE     REG(RADIO_BASE, 0x010)
#define RADIO_EVENTS_DISABLED   REG(RADIO_BASE, 0x110)
#define RADIO_SHORTS            REG(RADIO_BASE, 0x200)
#define RADIO_STATE             REG(RADIO_BASE, 0x400)
#define RADIO_MODE              REG(RADIO_BASE, 0x500)
#define RADIO_MODECNF0          REG(RADIO_BASE, 0x520)
#define RADIO_SFD               REG(RADIO_BASE, 0x560)
#define RADIO_CRCCNF            REG(RADIO_BASE, 0x600)
#define RADIO_CRCPOLY           REG(RADIO_BASE, 0x604)
#define RADIO_CRCINIT           REG(RADIO_BASE, 0x608)
#define RADIO_FREQUENCY         REG(RADIO_BASE, 0x708)
#define RADIO_TXPOWER           REG(RADIO_BASE, 0x70C)
#define RADIO_PCNF0             REG(RADIO_BASE, 0x710)
#define RADIO_PCNF1             REG(RADIO_BASE, 0x714)

/* Field values */
#define MODE_IEEE802154_250K    15UL
#define MODECNF0_RU_FAST        (1UL << 0)
#define MODECNF0_DTX_CENTER     (2UL << 8)
#define STATE_DISABLED          0UL
#define TXPOWER_0DBM            0x18UL          /* nRF54L encoding, not nRF52's 0x00 */
#define FREQUENCY_MAP_DEFAULT   (0UL << 8)      /* 2400 MHz + FREQUENCY */

#define PCNF0_LFLEN(n)          ((uint32_t)(n) << 0)
#define PCNF0_PLEN_32BIT_ZERO   (2UL << 24)     /* 802.15.4: 4-octet zero preamble */
#define PCNF0_CRCINC            (1UL << 26)     /* PHR length includes FCS */
#define PCNF1_MAXLEN(n)         ((uint32_t)(n) << 0)

#define CRCCNF_LEN_2            2UL
#define CRCCNF_SKIP_802154      (2UL << 8)      /* CRC over PSDU, no address */
#define CRC_POLY_802154         0x11021UL       /* x^16 + x^12 + x^5 + 1 */
#define SFD_802154              0xA7UL

#define WAIT_LIMIT              100000UL

static bool wait_nonzero(volatile uint32_t *reg)
{
    for (uint32_t i = 0; i < WAIT_LIMIT; i++) {
        if (*reg != 0U) {
            return true;
        }
    }
    return false;
}

void radio_802154_init(uint8_t channel)
{
    /* 802.15.4-2.4 GHz O-QPSK channels 11..26 only (2405..2480 MHz). */
    if (channel < 11U || channel > 26U) {
        return;
    }

    /* RADIO needs the HFXO; start it (harmless if already running). */
    CLOCK_EVENTS_XOSTARTED = 0;
    CLOCK_TASKS_XOSTART = 1;
    (void)wait_nonzero(&CLOCK_EVENTS_XOSTARTED);

    /* Configuration registers may only be written while DISABLED. */
    if (RADIO_STATE != STATE_DISABLED) {
        RADIO_EVENTS_DISABLED = 0;
        RADIO_TASKS_DISABLE = 1;
        (void)wait_nonzero(&RADIO_EVENTS_DISABLED);
        RADIO_EVENTS_DISABLED = 0;
    }

    RADIO_SHORTS   = 0;
    RADIO_MODE     = MODE_IEEE802154_250K;
    RADIO_MODECNF0 = MODECNF0_RU_FAST | MODECNF0_DTX_CENTER;

    /* Fc = 2405 + 5 * (k - 11) MHz, written as offset from 2400 MHz. */
    RADIO_FREQUENCY = FREQUENCY_MAP_DEFAULT | (5UL + 5UL * (uint32_t)(channel - 11U));

    /*
     * 0 dBm on every channel. US/FCC: the 2483.5 MHz restricted-band edge
     * limits power on channels 25/26; 0 dBm stays well inside it, but any
     * future power increase must add a per-channel back-off for 25 and 26.
     */
    RADIO_TXPOWER = TXPOWER_0DBM;

    /* PHR: 8-bit length (7 bits used), no S0/S1, 32-bit zero preamble, SFD 0xA7. */
    RADIO_PCNF0 = PCNF0_LFLEN(8) | PCNF0_PLEN_32BIT_ZERO | PCNF0_CRCINC;
    RADIO_PCNF1 = PCNF1_MAXLEN(127);            /* aMaxPhyPacketSize */
    RADIO_SFD   = SFD_802154;

    /* FCS: CRC-16/ITU-T (KERMIT), init 0, covering the whole MPDU. */
    RADIO_CRCCNF  = CRCCNF_LEN_2 | CRCCNF_SKIP_802154;
    RADIO_CRCPOLY = CRC_POLY_802154;
    RADIO_CRCINIT = 0;

    /* Caller sets PACKETPTR (PHR byte first) and triggers TASKS_TXEN. */
}
