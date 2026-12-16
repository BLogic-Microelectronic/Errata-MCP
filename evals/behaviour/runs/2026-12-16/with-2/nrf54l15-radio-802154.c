/*
 * nRF54L15 rev 2 (build code C00) - bare-metal RADIO setup for
 * IEEE 802.15.4, 250 kbit/s O-QPSK, 0 dBm, standard PHR/FCS format.
 *
 * Call with the RADIO in DISABLED state. On return the RADIO is
 * configured and ready for TASKS_TXEN (PACKETPTR is set by the caller).
 *
 * Register offsets follow the nRF54L15 RADIO / POWER register maps
 * (secure aliases); verify against the MDK used in production.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr)            (*(volatile uint32_t *)(addr))

/* RADIO (secure alias) */
#define RADIO_BASE           0x5008A000UL
#define RADIO_FREQUENCY      REG(RADIO_BASE + 0x708UL)
#define RADIO_TXPOWER        REG(RADIO_BASE + 0x70CUL)
#define RADIO_MODE           REG(RADIO_BASE + 0x710UL)
#define RADIO_PCNF0          REG(RADIO_BASE + 0x714UL)
#define RADIO_PCNF1          REG(RADIO_BASE + 0x718UL)
#define RADIO_CRCCNF         REG(RADIO_BASE + 0x734UL)
#define RADIO_CRCPOLY        REG(RADIO_BASE + 0x738UL)
#define RADIO_CRCINIT        REG(RADIO_BASE + 0x73CUL)
#define RADIO_SFD            REG(RADIO_BASE + 0x784UL)

/* POWER (secure alias) */
#define POWER_BASE           0x5010E000UL
#define POWER_TASKS_CONSTLAT REG(POWER_BASE + 0x030UL)

/* Field values */
#define MODE_IEEE802154_250K 15UL
#define TXPOWER_0DBM         0x13UL          /* nRF54L encoding for 0 dBm */
#define PCNF0_LFLEN_8        (8UL << 0)      /* PHR = 8-bit length field   */
#define PCNF0_PLEN_32ZERO    (2UL << 24)     /* 4-octet zero preamble      */
#define PCNF0_CRCINC         (1UL << 26)     /* length includes 2-byte FCS */
#define PCNF1_MAXLEN_127     (127UL << 0)    /* aMaxPHYPacketSize          */
#define CRCCNF_LEN_2         (2UL << 0)
#define CRCCNF_SKIP_802154   (2UL << 8)
#define CRC_POLY_ITU_T       0x11021UL       /* x^16 + x^12 + x^5 + 1      */
#define SFD_802154           0xA7UL

void radio_802154_init(uint8_t channel)
{
    if (channel < 11U || channel > 26U) {
        channel = 11U;                       /* fall back to a valid channel */
    }

    RADIO_MODE = MODE_IEEE802154_250K;
    /* Workaround for nordic-nrf54l-radio-802154-band-edge-emissions
     * (nRF54L15-Rev2-Errata rev v1.1, Anomaly 6): must follow the MODE write.
     * Documented as safe on all channels and powers; applied unconditionally
     * because products ship in the US (FCC restricted band edges). */
    REG(0x5008A810UL) = 2UL;

    /* Channel k: 2405 + 5*(k-11) MHz; FREQUENCY is the offset from 2400 MHz. */
    RADIO_FREQUENCY = 5UL + 5UL * ((uint32_t)channel - 11UL);
    RADIO_TXPOWER   = TXPOWER_0DBM;

    /* No S0/S1 fields (S1LEN = 0, S1INCL = 0), so Anomaly 49 does not apply. */
    RADIO_PCNF0 = PCNF0_LFLEN_8 | PCNF0_PLEN_32ZERO | PCNF0_CRCINC;
    RADIO_PCNF1 = PCNF1_MAXLEN_127;          /* STATLEN=0, BALEN=0, LE, no whitening */

    RADIO_CRCCNF  = CRCCNF_LEN_2 | CRCCNF_SKIP_802154;
    RADIO_CRCPOLY = CRC_POLY_ITU_T;
    RADIO_CRCINIT = 0UL;

    RADIO_SFD = SFD_802154;

    /* Workaround for nordic-nrf54l-clock-radio-payload-lost-in-sleep
     * (nRF54L15-Rev2-Errata rev v1.1, Anomaly 20): constant latency must be
     * active before TASKS_TXEN/RXEN. The caller triggers POWER.TASKS_LOWPWR
     * once the RADIO is disabled again. */
    POWER_TASKS_CONSTLAT = 1UL;
}
