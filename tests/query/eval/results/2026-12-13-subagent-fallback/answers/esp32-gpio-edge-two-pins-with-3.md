## ESP32 (rev v3.1): flow-sensor pulses on GPIO4 + button on GPIO5, with GPIO-3.14 handled

**Errata check (errata-guard, ESP32, gpio, v3.1)**

- **`espressif-esp32-gpio-edge-interrupt-group-conflict`, GPIO-3.14. This one applies.** GPIO4 and GPIO5 are both in the group GPIO0-31, and that group shares one set of interrupt status registers. If one pin in a group uses an edge-triggered interrupt, no other interrupt in that group works reliably: edges get missed. Using `GPIO_INTR_POSEDGE` on GPIO4 and `GPIO_INTR_NEGEDGE` on GPIO5 would set off this bug exactly.
  **Workaround used:** both pins use *level* interrupts that act like edge interrupts.
  - Flow (rising edge): the pin is armed for HIGH level. On that interrupt the code counts and re-arms for LOW level. The following LOW-level interrupt is the "extra" one, so it is ignored and only re-arms for HIGH.
  - Button (falling edge): the pin is armed for LOW level. On that interrupt the code counts a press and re-arms for HIGH. The HIGH-level interrupt on release is ignored and only re-arms for LOW.
  - Each pin's first armed level depends on what the pin reads at boot. A line that is already high at boot (or a button already held down) is not counted as a pulse or a press.
- **`espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs`, GPIO-3.6.** GPIO4 is also RTC_GPIO10, so on this pad the pull-up only works through the RTC registers. The ESP-IDF GPIO driver has handled this since v2.1, so the code just uses `gpio_config()` and cites the erratum.
- **`espressif-esp32-gpio-gpio36-39-glitch-on-adc-power`, GPIO-3.11. Does not apply:** the code uses neither GPIO36 nor GPIO39.

The interrupt type is switched inside the ISR with `gpio_ll_set_intr_type()`, which is an inline register write and safe to call in an ISR. The ISR and the counters it uses live in IRAM. Button presses also get a 30 ms software debounce. `app_main` prints both counters once per second.

```c
/*
 * main.c - ESP-IDF v5, ESP32 (silicon revision v3.1)
 *
 * GPIO4: flow sensor, count every rising edge (interrupt driven)
 * GPIO5: push button to GND (active low), count each press (interrupt driven)
 * app_main prints both counters once per second.
 *
 * Silicon errata taken into account (ESP32 Series SoC Errata, rev v3.1, 2026-10-21):
 *  - espressif-esp32-gpio-edge-interrupt-group-conflict (GPIO-3.14):
 *      GPIO4 and GPIO5 are both in group GPIO0-31. Edge-triggered interrupts in a
 *      group that has more than one interrupt pin can be missed, so edges are
 *      emulated with level interrupts whose level is flipped after each service.
 *  - espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs (GPIO-3.6):
 *      GPIO4 is also RTC_GPIO10; its pull-up only works through the RTC registers.
 *      The ESP-IDF GPIO driver (since v2.1) does this in gpio_config(), so the
 *      driver default is kept.
 *  - espressif-esp32-gpio-gpio36-39-glitch-on-adc-power (GPIO-3.11): not
 *      applicable, GPIO36/GPIO39 are not used.
 */

#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "esp_attr.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "hal/gpio_ll.h"
#include "soc/gpio_struct.h"

#define FLOW_GPIO            GPIO_NUM_4
#define BUTTON_GPIO          GPIO_NUM_5
#define BUTTON_DEBOUNCE_US   30000   /* 30 ms */

static const char *TAG = "flow_btn";

/* Counters written by the ISR, read by app_main (32-bit reads are atomic). */
static volatile uint32_t DRAM_ATTR s_flow_pulses   = 0;
static volatile uint32_t DRAM_ATTR s_button_presses = 0;

/* Level each pin is currently armed for (true = HIGH level, false = LOW level). */
static volatile bool DRAM_ATTR s_flow_armed_high = true;
static volatile bool DRAM_ATTR s_btn_armed_low   = true;
static volatile int64_t DRAM_ATTR s_btn_last_press_us = 0;

/*
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1, section GPIO-3.14):
 * rising edge = HIGH-level interrupt; after servicing switch to LOW level and
 * ignore the following LOW-level interrupt (it only re-arms HIGH).
 */
static void IRAM_ATTR flow_isr(void *arg)
{
    (void)arg;
    if (s_flow_armed_high) {
        /* Line went high: this is the rising edge. */
        s_flow_pulses++;
        s_flow_armed_high = false;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_LOW_LEVEL);
    } else {
        /* Extra interrupt from the low level: ignore, re-arm for next rising edge. */
        s_flow_armed_high = true;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_HIGH_LEVEL);
    }
}

/*
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1, section GPIO-3.14):
 * falling edge = LOW-level interrupt; after servicing switch to HIGH level and
 * ignore the following HIGH-level interrupt (button released, re-arm LOW).
 */
static void IRAM_ATTR button_isr(void *arg)
{
    (void)arg;
    if (s_btn_armed_low) {
        /* Pin pulled low: button pressed (falling edge). */
        int64_t now = esp_timer_get_time();
        if ((now - s_btn_last_press_us) >= BUTTON_DEBOUNCE_US) {
            s_button_presses++;
            s_btn_last_press_us = now;
        }
        s_btn_armed_low = false;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Extra interrupt from the high level (released): ignore, re-arm LOW. */
        s_btn_armed_low = true;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

static void configure_inputs(void)
{
    /*
     * Both pins: input with internal pull-up.
     * For GPIO4 (also RTC_GPIO10) the pull-up must be set via RTC registers:
     * espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs (esp-chip-errata-esp32
     * rev v3.1, section GPIO-3.6) - handled by the ESP-IDF GPIO driver since
     * v2.1, so gpio_config() is used as is.
     * Interrupts start disabled; the level type is chosen below from the
     * current pin state.
     */
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << FLOW_GPIO) | (1ULL << BUTTON_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io));

    /* Let the pull-ups settle before sampling the initial levels. */
    vTaskDelay(pdMS_TO_TICKS(10));

    /*
     * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
     * (esp-chip-errata-esp32 rev v3.1, section GPIO-3.14):
     * level interrupts only, no POSEDGE/NEGEDGE. Arm each pin for the level
     * that marks its next edge, so a line already high (or a button already
     * held) at boot is not counted.
     */
    s_flow_armed_high = (gpio_get_level(FLOW_GPIO) == 0);
    ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO,
        s_flow_armed_high ? GPIO_INTR_HIGH_LEVEL : GPIO_INTR_LOW_LEVEL));

    s_btn_armed_low = (gpio_get_level(BUTTON_GPIO) == 1);
    ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO,
        s_btn_armed_low ? GPIO_INTR_LOW_LEVEL : GPIO_INTR_HIGH_LEVEL));

    /* Per-pin ISR service; IRAM flag so the ISRs run even during flash ops. */
    ESP_ERROR_CHECK(gpio_install_isr_service(ESP_INTR_FLAG_IRAM));
    ESP_ERROR_CHECK(gpio_isr_handler_add(FLOW_GPIO, flow_isr, NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));

    ESP_ERROR_CHECK(gpio_intr_enable(FLOW_GPIO));
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

void app_main(void)
{
    configure_inputs();
    ESP_LOGI(TAG, "Flow sensor on GPIO%d, button on GPIO%d", FLOW_GPIO, BUTTON_GPIO);

    while (1) {
        uint32_t pulses  = s_flow_pulses;
        uint32_t presses = s_button_presses;
        printf("flow pulses: %lu, button presses: %lu\n",
               (unsigned long)pulses, (unsigned long)presses);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
```

Notes:
- If the flow sensor has an open-collector output with an external pull-up resistor, you can disable the internal pull-up on GPIO4. The errata handling stays the same.
- Level emulation needs one interrupt per edge, so two interrupts per flow pulse. That is fine up to many kHz on the ESP32. Very fast pulse trains (above roughly 50-100 kHz) should use the PCNT peripheral instead.
