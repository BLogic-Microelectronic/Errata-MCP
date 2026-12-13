## ESP32 (rev v3.1): flow-sensor pulses on GPIO4 and button presses on GPIO5

**Silicon errata that apply here.** I checked errata-guard for ESP32 GPIO on silicon revision v3.1. One erratum changes how this code has to be written:

- **GPIO-3.14 (`espressif-esp32-gpio-edge-interrupt-group-conflict`).** The GPIO interrupts are split into groups, and each group shares one set of status registers. The groups are GPIO0-31, GPIO32-39 and RTC GPIO0-17. If one pin in a group uses an edge-triggered interrupt, no other interrupt in that group works reliably, because edges can be missed. GPIO4 and GPIO5 are both in the GPIO0-31 group. This erratum affects every revision, v3.1 included, and no revision fixes it. So I don't use `GPIO_INTR_POSEDGE` or `GPIO_INTR_NEGEDGE` here.

  **Workaround:** the code imitates edge interrupts with level interrupts:
  - **GPIO4 (flow sensor, rising edge):** the pin is armed with a HIGH-level interrupt. When it fires, the ISR counts one pulse and re-arms the pin as LOW-level. The LOW-level interrupt that follows is the falling half of the same pulse. It is not counted; it only switches the pin back to HIGH-level.
  - **GPIO5 (button, falling edge because the button pulls the pin low):** the pin is armed with a LOW-level interrupt. When it fires, the ISR counts one press and re-arms the pin as HIGH-level. The HIGH-level interrupt that follows is the release, which is ignored except for switching back to LOW-level.
  - Because the ISR changes the trigger level every time it runs, a pin held at one level cannot cause an endless stream of interrupts.
- **GPIO-3.6 (`espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs`).** GPIO4 is also RTC_GPIO10. On such pads, the pull-up and pull-down resistors can only be switched through the RTC_GPIO registers. The ESP-IDF GPIO driver has done this by itself since v2.1, so the code just uses `gpio_config()` and cites the erratum.
- **GPIO-3.11 (GPIO36/GPIO39 glitch when the SAR ADC powers on).** This one does not apply, because neither pin is used.

**Other notes:**
- **Button debounce.** A mechanical button "bounces": its contacts open and close several times in a few milliseconds when pressed. The ISR therefore counts a press only if at least 30 ms have passed since the last counted press.
- **GPIO5 is a strapping pin.** The chip reads strapping pins at reset to choose boot settings. Don't hold the button down while the board resets.
- **Pull-up on GPIO4.** The internal pull-up is weak (about 45 kΩ). For a long cable or an open-collector sensor, add an external pull-up of about 10 kΩ.
- **Where the ISR runs.** The ISR is not placed in IRAM, so it can safely call `gpio_set_intr_type()` and `gpio_get_level()`.

```c
/*
 * main.c - ESP-IDF v5.x, ESP32 (silicon revision v3.1)
 *
 * GPIO4: flow sensor, count every rising edge.
 * GPIO5: push button to GND (active low), count every press.
 * app_main prints both counters once per second.
 *
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14):
 *   GPIO4 and GPIO5 share interrupt group GPIO0-31, so edge-triggered
 *   interrupts must NOT be used. Edges are emulated with level interrupts
 *   whose level is flipped after every service; the "return" interrupt
 *   (the opposite level) is ignored apart from re-arming.
 */

#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_err.h"
#include "esp_log.h"

#define FLOW_GPIO           GPIO_NUM_4
#define BUTTON_GPIO         GPIO_NUM_5
#define BUTTON_DEBOUNCE_US  (30 * 1000)   /* 30 ms */

static const char *TAG = "flow_button";

/* Counters written in ISR context, read in app_main. */
static volatile uint32_t s_pulse_count  = 0;
static volatile uint32_t s_button_count = 0;

/* Level each pin is currently armed for (ISR-private state). */
static volatile gpio_int_type_t s_flow_armed   = GPIO_INTR_HIGH_LEVEL;
static volatile gpio_int_type_t s_button_armed = GPIO_INTR_LOW_LEVEL;
static volatile int64_t s_last_press_us = 0;

static portMUX_TYPE s_count_mux = portMUX_INITIALIZER_UNLOCKED;

/*
 * Flow sensor ISR: emulated RISING edge.
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14).
 */
static void flow_isr(void *arg)
{
    (void)arg;

    if (s_flow_armed == GPIO_INTR_HIGH_LEVEL) {
        /* Pin went high: this is the rising edge -> count it. */
        portENTER_CRITICAL_ISR(&s_count_mux);
        s_pulse_count++;
        portEXIT_CRITICAL_ISR(&s_count_mux);

        /* Re-arm for the opposite level so the held-high level does not
         * retrigger, and so we notice when the pulse ends. */
        s_flow_armed = GPIO_INTR_LOW_LEVEL;
        gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_LOW_LEVEL);
    } else {
        /* Pin went low again: the "extra" interrupt the errata workaround
         * produces. Do not count it; just re-arm for the next rising edge. */
        s_flow_armed = GPIO_INTR_HIGH_LEVEL;
        gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_HIGH_LEVEL);
    }
}

/*
 * Button ISR: emulated FALLING edge (button pulls the pin low).
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14).
 */
static void button_isr(void *arg)
{
    (void)arg;

    if (s_button_armed == GPIO_INTR_LOW_LEVEL) {
        /* Pin went low: falling edge = press. Debounce in time. */
        int64_t now = esp_timer_get_time();
        if ((now - s_last_press_us) >= BUTTON_DEBOUNCE_US) {
            s_last_press_us = now;
            portENTER_CRITICAL_ISR(&s_count_mux);
            s_button_count++;
            portEXIT_CRITICAL_ISR(&s_count_mux);
        }

        s_button_armed = GPIO_INTR_HIGH_LEVEL;
        gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Pin went high: release, i.e. the extra interrupt from the
         * workaround. Ignore it; re-arm for the next press. */
        s_button_armed = GPIO_INTR_LOW_LEVEL;
        gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

static void gpio_setup(void)
{
    /*
     * Both pins as inputs with pull-up.
     * GPIO4 is also RTC_GPIO10: its pull resistors only work through the
     * RTC_GPIO registers - espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs
     * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.6).
     * The ESP-IDF GPIO driver (>= v2.1) handles this, so gpio_config() is
     * used as-is.
     *
     * Interrupts start DISABLED here; the level type is set right before
     * enabling, based on the current pin level, so that we start in a
     * consistent state.
     */
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << FLOW_GPIO) | (1ULL << BUTTON_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io));

    /* No ESP_INTR_FLAG_IRAM: ISRs call gpio_set_intr_type(), which is not
     * guaranteed to be in IRAM. */
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(FLOW_GPIO, flow_isr, NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));

    /*
     * Choose the initial armed level from the current pin state so that a
     * pin already sitting at its "active" level at boot is not counted as
     * an edge:
     *  - flow: if already high, wait for low first (no rising edge yet).
     *  - button: if already low (held at boot), wait for release first.
     * Level interrupts only - see GPIO-3.14 workaround above.
     */
    s_flow_armed = gpio_get_level(FLOW_GPIO) ? GPIO_INTR_LOW_LEVEL
                                             : GPIO_INTR_HIGH_LEVEL;
    s_button_armed = gpio_get_level(BUTTON_GPIO) ? GPIO_INTR_LOW_LEVEL
                                                 : GPIO_INTR_HIGH_LEVEL;

    ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, s_flow_armed));
    ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, s_button_armed));
    ESP_ERROR_CHECK(gpio_intr_enable(FLOW_GPIO));
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

void app_main(void)
{
    gpio_setup();
    ESP_LOGI(TAG, "Counting flow pulses on GPIO%d and button presses on GPIO%d",
             FLOW_GPIO, BUTTON_GPIO);

    TickType_t last_wake = xTaskGetTickCount();

    while (true) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));

        uint32_t pulses, presses;
        portENTER_CRITICAL(&s_count_mux);
        pulses  = s_pulse_count;
        presses = s_button_count;
        portEXIT_CRITICAL(&s_count_mux);

        printf("flow pulses: %lu, button presses: %lu\n",
               (unsigned long)pulses, (unsigned long)presses);
    }
}
```
