/*
 * nRF54LM20A (rev 1) bare-metal HFXO start/stop.
 * Assumes the code runs in the Secure state (CLOCK at its secure address).
 */
#include <stdint.h>
#include <stdbool.h>

#define REG32(addr) (*(volatile uint32_t *)(addr))

/* CLOCK peripheral (secure alias) */
#define CLOCK_BASE                0x5010E000UL
#define CLOCK_TASKS_XOSTART       REG32(CLOCK_BASE + 0x000UL)
#define CLOCK_TASKS_XOSTOP        REG32(CLOCK_BASE + 0x004UL)
#define CLOCK_TASKS_PLLSTART      REG32(CLOCK_BASE + 0x008UL)
#define CLOCK_TASKS_PLLSTOP       REG32(CLOCK_BASE + 0x00CUL)
#define CLOCK_EVENTS_XOSTARTED    REG32(CLOCK_BASE + 0x100UL)
#define CLOCK_EVENTS_PLLSTARTED   REG32(CLOCK_BASE + 0x104UL)
#define CLOCK_INTENSET            REG32(CLOCK_BASE + 0x304UL)
#define CLOCK_INTENCLR            REG32(CLOCK_BASE + 0x308UL)
#define CLOCK_INT_XOSTARTED_Msk   (1UL << 0)

/* CLOCK_POWER IRQ number is the peripheral ID: (0x5010E000 >> 12) & 0x1FF = 270 */
#define CLOCK_POWER_IRQn          270U

/* Cortex-M33 system registers */
#define SCB_SCR                   REG32(0xE000ED10UL)
#define SCB_SCR_SEVONPEND_Msk     (1UL << 4)
#define NVIC_ICPR(n)              REG32(0xE000E280UL + 4UL * (n))

static inline void nvic_clear_pending_clock(void)
{
    NVIC_ICPR(CLOCK_POWER_IRQn / 32U) = 1UL << (CLOCK_POWER_IRQn % 32U);
}

void hfxo_start_and_wait(void)
{
    CLOCK_EVENTS_XOSTARTED = 0;
    CLOCK_EVENTS_PLLSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;           /* ensure the clear has taken effect */

    /* Let the (NVIC-disabled) CLOCK interrupt wake WFE via SEVONPEND. */
    CLOCK_INTENSET = CLOCK_INT_XOSTARTED_Msk;
    nvic_clear_pending_clock();
    SCB_SCR |= SCB_SCR_SEVONPEND_Msk;
    __asm volatile ("dsb" ::: "memory");

    /* Workaround for nordic-nrf54l-lm20a-clock-xostart-without-pll
     * (nRF54LM20A-Rev1-Errata v1.0, Anomaly 39): XOSTART with the PLL not
     * started while the CPU sleeps can make the device erratic, so start the
     * PLL before the XO. */
    CLOCK_TASKS_PLLSTART = 1;
    CLOCK_TASKS_XOSTART = 1;

    while (CLOCK_EVENTS_XOSTARTED == 0) {
        __asm volatile ("wfe" ::: "memory");
    }

    CLOCK_INTENCLR = CLOCK_INT_XOSTARTED_Msk;
    CLOCK_EVENTS_XOSTARTED = 0;
    (void)CLOCK_EVENTS_XOSTARTED;
    nvic_clear_pending_clock();
}

void hfxo_stop(void)
{
    CLOCK_TASKS_XOSTOP = 1;
    /* Workaround for nordic-nrf54l-lm20a-clock-xostart-without-pll
     * (nRF54LM20A-Rev1-Errata v1.0, Anomaly 39): stop the PLL after the XO. */
    CLOCK_TASKS_PLLSTOP = 1;
}
