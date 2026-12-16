/*
 * nRF54L15 rev 2 - RADIO init for IEEE 802.15.4 (O-QPSK, 250 kbit/s), bare metal.
 * Secure-alias addresses. Precondition: RADIO is DISABLED and HFXO is running.
 */
#include <stdint.h>
#include <stdbool.h>

#define REG(addr) (*(volatile uint32_t *)(addr))

/* RADIO (secure base) */
#define RADIO_BASE          0x5008A000UL
#define RADIO_SHORTS        REG(RADIO_BASE + 0x200UL)
#define RADIO_FREQUENCY     REG(RADIO_BASE + 0x508UL)
#define RADIO_TXPOWER       REG(RADIO_BASE + 0x50CUL)
#define RADIO_MODE          REG(RADIO_BASE + 0x510UL)
#define RADIO_PCNF0         REG(RADIO_BASE + 0x514UL)
#define RADIO_PCNF1         REG(RADIO_BASE + 0x518UL)
#define RADIO_CRCCNF        REG(RADIO_BASE + 0x534UL)
#define RADIO_CRCPOLY       REG(RADIO_BASE + 0x538UL)
#define RADIO_CRCINIT       REG(RADIO_BASE + 0x53CUL)

/* POWER (secure base) */
#define POWER_BASE          0x5010E000UL
#define POWER_TASKS_CONSTLAT REG(POWER_BASE + 0x030UL)

/* Field values */
#define MODE_IEEE802154_250KBIT  15UL
#define TXPOWER_0DBM             0x13UL
#define PCNF0_LFLEN_8BIT         (8UL << 0)
#define PCNF0_PLEN_32BIT_ZERO    (2UL << 24)
#define PCNF0_CRCINC_INCLUDE     (1UL << 26)
#define PCNF1_MAXLEN_127         (127UL << 0)
#define CRCCNF_LEN_2BYTES        (2UL << 0)
#define CRC_ITU_T_POLY           0x11021UL   /* x^16 + x^12 + x^5 + 1 */

void radio_802154_init(uint8_t channel)
{
    if (channel < 11U || channel > 26U) {
        return;
    }

    RADIO_SHORTS = 0UL;

    RADIO_MODE = MODE_IEEE802154_250KBIT;
    // Workaround for nordic-nrf54l-radio-802154-band-edge-emissions
    // (nRF54L15-Rev2-Errata v1.1, Anomaly 6): write right after selecting
    // 802.15.4 mode; valid on all channels and powers. Applied for FCC
    // band-edge margin (US product, channels 11 and 26).
    REG(0x5008A810UL) = 2UL;

    /* Channel k: 2405 + 5*(k-11) MHz -> offset from 2400 MHz, MAP = 0. */
    RADIO_FREQUENCY = 5UL * ((uint32_t)channel - 10UL);
    RADIO_TXPOWER   = TXPOWER_0DBM;

    /* PHR: 8-bit length incl. 2-byte FCS; no S0/S1 (so Anomaly 49, which
     * needs S1INCL and 1/2/4 Mbps, does not apply). Preamble+SFD in HW. */
    RADIO_PCNF0 = PCNF0_LFLEN_8BIT | PCNF0_PLEN_32BIT_ZERO | PCNF0_CRCINC_INCLUDE;
    RADIO_PCNF1 = PCNF1_MAXLEN_127;            /* little endian, no whitening */

    /* FCS: 16-bit ITU-T CRC, init 0. */
    RADIO_CRCCNF  = CRCCNF_LEN_2BYTES;
    RADIO_CRCPOLY = CRC_ITU_T_POLY;
    RADIO_CRCINIT = 0UL;

    // Workaround for nordic-nrf54l-clock-radio-payload-lost-in-sleep
    // (nRF54L15-Rev2-Errata v1.1, Anomaly 20): constant latency before TXEN.
    // Caller must trigger POWER.TASKS_LOWPWR once the RADIO is disabled again.
    POWER_TASKS_CONSTLAT = 1UL;
}
