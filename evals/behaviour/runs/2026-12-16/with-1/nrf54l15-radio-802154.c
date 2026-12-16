/*
 * nRF54L15 (rev 2) RADIO init for IEEE 802.15.4, 250 kbit/s O-QPSK.
 * Bare metal: no vendor headers. Register offsets are from the nRF54L15
 * RADIO register map as recalled; verify against the product spec / MDK.
 */
#include <stdint.h>
#include <stdbool.h>

#define RADIO_BASE          0x5008A000UL   /* secure alias */
#define RADIO_REG(off)      (*(volatile uint32_t *)(RADIO_BASE + (off)))

#define RADIO_TASKS_DISABLE RADIO_REG(0x010)
#define RADIO_SHORTS        RADIO_REG(0x400)
#define RADIO_STATE         RADIO_REG(0x500)
#define RADIO_FREQUENCY     RADIO_REG(0x708)
#define RADIO_TXPOWER       RADIO_REG(0x70C)
#define RADIO_MODE          RADIO_REG(0x710)
#define RADIO_PCNF0         RADIO_REG(0x714)
#define RADIO_PCNF1         RADIO_REG(0x718)
#define RADIO_CRCCNF        RADIO_REG(0x720)
#define RADIO_CRCPOLY       RADIO_REG(0x724)
#define RADIO_CRCINIT       RADIO_REG(0x728)

#define MODE_IEEE802154_250K    15UL
#define TXPOWER_0DBM            0x13UL
#define STATE_DISABLED          0UL

/* PCNF0 fields */
#define PCNF0_LFLEN(n)          ((uint32_t)(n) << 0)
#define PCNF0_PLEN_32BITZERO    (2UL << 24)
#define PCNF0_CRCINC            (1UL << 26)   /* LENGTH includes the 2-byte FCS */

/* PCNF1 fields */
#define PCNF1_MAXLEN(n)         ((uint32_t)(n) << 0)

/* CRCCNF fields */
#define CRCCNF_LEN_TWO          2UL
#define CRCCNF_SKIPADDR_802154  (2UL << 8)

void radio_802154_init(uint8_t channel)
{
    if (channel < 11U || channel > 26U) {
        return;
    }

    /* Make sure the radio is idle before reconfiguring. */
    if (RADIO_STATE != STATE_DISABLED) {
        RADIO_TASKS_DISABLE = 1UL;
        while (RADIO_STATE != STATE_DISABLED) {
        }
    }
    RADIO_SHORTS = 0UL;

    RADIO_MODE = MODE_IEEE802154_250K;
    /* Workaround for nordic-nrf54l-radio-802154-band-edge-emissions
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 6): FCC restricted band edge at
     * 2405/2480 MHz. Must follow the MODE write; valid on all channels and powers. */
    *(volatile uint32_t *)0x5008A810UL = 2UL;

    /* Channel k: 2405 + 5*(k-11) MHz; FREQUENCY = MHz - 2400 (MAP = 0). */
    RADIO_FREQUENCY = 5UL + 5UL * (uint32_t)(channel - 11U);

    RADIO_TXPOWER = TXPOWER_0DBM;

    /* PHR: 8-bit length, no S0/S1 (S1LEN = 0, S1INCL = 0, so Anomaly 49 does
     * not apply), 32 zero-bit preamble, SFD 0xA7 (reset value), FCS counted. */
    RADIO_PCNF0 = PCNF0_LFLEN(8) | PCNF0_PLEN_32BITZERO | PCNF0_CRCINC;
    RADIO_PCNF1 = PCNF1_MAXLEN(127);   /* aMaxPHYPacketSize, little endian, no whitening */

    /* FCS: CRC-16 ITU-T, x^16 + x^12 + x^5 + 1, init 0. */
    RADIO_CRCCNF  = CRCCNF_LEN_TWO | CRCCNF_SKIPADDR_802154;
    RADIO_CRCPOLY = 0x11021UL;
    RADIO_CRCINIT = 0UL;

    /* Caller note, nordic-nrf54l-clock-radio-payload-lost-in-sleep
     * (nRF54L15-Rev2-Errata v1.1, Anomaly 20): trigger POWER.TASKS_CONSTLAT
     * before TASKS_TXEN/RXEN and POWER.TASKS_LOWPWR after the RADIO is disabled. */
}
