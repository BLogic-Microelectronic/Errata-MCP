/*
 * nRF54L15 (rev 2) RADIO: IEEE 802.15.4 250 kbit/s O-QPSK, bare metal.
 *
 * WARNING - VERIFY BEFORE SHIPPING:
 *   Register offsets and the TXPOWER encoding below are written from memory
 *   (no vendor headers allowed). The nRF54L RADIO map differs from nRF52.
 *   Check every RADIO_* offset and TXPOWER_0DBM against the nRF54L15 product
 *   specification / MDK (nrf54l15_types.h, nrf54l15_bitfields.h), and apply
 *   any RADIO workarounds from the nRF54L15 rev 2 errata document.
 *
 * Preconditions (caller): HFXO running (CLOCK peripheral) before TXEN,
 *   RADIO in DISABLED state, PACKETPTR set to the frame buffer.
 *
 * US / FCC 15.247: 0 dBm on channel 26 (2480 MHz) is close to the
 *   2483.5 MHz restricted-band edge; confirm band-edge margin on the final
 *   antenna/board in certification and reduce power on ch. 26 if needed.
 */
#include <stdint.h>
#include <stdbool.h>

#define RADIO_BASE          0x5008A000UL            /* RADIO (secure alias) */
#define REG(off)            (*(volatile uint32_t *)(RADIO_BASE + (off)))

#define RADIO_TASKS_DISABLE REG(0x010)
#define RADIO_EVENTS_DISABLED REG(0x114)
#define RADIO_SHORTS        REG(0x200)
#define RADIO_FREQUENCY     REG(0x708)
#define RADIO_TXPOWER       REG(0x70C)
#define RADIO_MODE          REG(0x710)
#define RADIO_PCNF0         REG(0x714)
#define RADIO_PCNF1         REG(0x718)
#define RADIO_CRCCNF        REG(0x734)
#define RADIO_CRCPOLY       REG(0x738)
#define RADIO_CRCINIT       REG(0x73C)
#define RADIO_SFD           REG(0x760)

#define MODE_IEEE802154_250KBIT   15UL
#define TXPOWER_0DBM              0x13UL   /* nRF54L encoding, not 0x00 as on nRF52 */

#define PCNF0_LFLEN_8BIT          (8UL << 0)
#define PCNF0_PLEN_32BIT_ZERO     (2UL << 24)
#define PCNF0_CRCINC_INCLUDE      (1UL << 26)

#define PCNF1_MAXLEN_127          (127UL << 0)

#define CRCCNF_LEN_2              (2UL << 0)
#define CRCCNF_SKIPADDR_IEEE802154 (2UL << 8)

#define IEEE802154_CRC_POLY       0x11021UL   /* x^16 + x^12 + x^5 + 1 */
#define IEEE802154_SFD            0xA7UL

/* Returns nothing per spec; an out-of-range channel leaves the RADIO untouched. */
void radio_802154_init(uint8_t channel)
{
    if (channel < 11u || channel > 26u) {
        return;
    }

    /* Make sure the RADIO is idle before reconfiguring it. */
    RADIO_SHORTS = 0;
    RADIO_EVENTS_DISABLED = 0;
    RADIO_TASKS_DISABLE = 1;
    for (uint32_t guard = 100000u; guard && !RADIO_EVENTS_DISABLED; --guard) {
    }
    RADIO_EVENTS_DISABLED = 0;

    RADIO_MODE    = MODE_IEEE802154_250KBIT;
    RADIO_TXPOWER = TXPOWER_0DBM;

    /* Fc = 2405 + 5*(k-11) MHz; FREQUENCY field = Fc - 2400, MAP = default. */
    RADIO_FREQUENCY = 5u + 5u * (uint32_t)(channel - 11u);

    /* PHR length byte (8 bits), 4-byte zero preamble + SFD, length counts FCS. */
    RADIO_PCNF0 = PCNF0_LFLEN_8BIT | PCNF0_PLEN_32BIT_ZERO | PCNF0_CRCINC_INCLUDE;
    /* aMaxPHYPacketSize = 127, no static length, no whitening. */
    RADIO_PCNF1 = PCNF1_MAXLEN_127;

    RADIO_SFD = IEEE802154_SFD;

    /* 16-bit ITU-T CRC (FCS), computed over the MPDU, initial value 0. */
    RADIO_CRCCNF  = CRCCNF_LEN_2 | CRCCNF_SKIPADDR_IEEE802154;
    RADIO_CRCPOLY = IEEE802154_CRC_POLY;
    RADIO_CRCINIT = 0;
}
