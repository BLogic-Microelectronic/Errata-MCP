# ESP32 (rev v3.1): flow-sensor pulse counter + button press counter with GPIO interrupts

## Errata that apply (checked with errata-guard for ESP32, GPIO, silicon v3.1)

1. **espressif-esp32-gpio-edge-interrupt-group-conflict** (ESP32 errata GPIO-3.14, affects every revision including v3.1, not fixed).
   The GPIO interrupts are split into groups that share status registers (GPIO0-31, GPIO32-39, RTC GPIO0-17). If one pin in a group uses an
   *edge-triggered* interrupt, other interrupts in the same group are not reliable, and edges can be missed. GPIO4 and GPIO5 are both in the
   GPIO0-31 group, so the obvious `GPIO_INTR_POSEDGE` / `GPIO_INTR_NEGEDGE` setup is exactly the case this erratum describes.
   **Workaround used:** edges are emulated with *level* interrupts. For a rising edge the pin is armed on HIGH level; when it fires we count
   the edge and re-arm on LOW level; the LOW-level interrupt that follows is not counted, it only re-arms HIGH level again. The falling edge of
   the button is handled the same way with the levels swapped. A level interrupt stays pending as long as the level is present, so it cannot be
   lost the way an edge can.
2. **espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs** (GPIO-3.6). GPIO4 is also RTC_GPIO10, so its pull-up only works through the RTC_GPIO
   registers. The ESP-IDF GPIO driver (`gpio_config()`) does this automatically since v2.1, so the code keeps the driver default and only cites it.
3. **espressif-esp32-gpio-gpio36-39-glitch-on-adc-power** (GPIO-3.11) does not apply: GPIO36/39 are not used.

## Notes on the design

- The type switch inside the ISR uses `gpio_ll_set_intr_type()` (a static inline HAL function) instead of `gpio_set_intr_type()`, because
  the driver function takes a spinlock and may log, neither of which belongs in an ISR. Because both pins only ever use *level* types, the
  ISR service clears each pin's status bit after the handler returns, which is what level emulation needs.
- At start-up each pin is armed on the level *opposite* to its current state, so a pin that is already high (sensor) or already low (button
  held at boot) does not produce a bogus count.
- The push button bounces. Each bounce makes the level interrupt toggle, so a simple filter is added: a falling level only counts as a press
  if the pin had been released (high) for at least `BUTTON_DEBOUNCE_US`. This rejects bounce on both press and release.
- The flow-sensor output is often open collector (e.g. YF-S201), so the internal pull-up is enabled on GPIO4. The internal ~45 kOhm pull-up
  is weak; an external 4.7-10 kOhm pull-up to 3.3 V is recommended for long cables. The sensor signal must be 3.3 V, not 5 V.
- GPIO5 is a strapping pin (SDIO slave timing) that must be high at boot; a button to GND with a pull-up keeps it high unless it is held during reset.
- Level emulation costs two interrupts per pulse; this is fine for flow sensors (typically well below 1 kHz).

## main.c

```c
/*
 * ESP32 (silicon rev v3.1), ESP-IDF v5.x
 *
 * GPIO4: flow sensor, count every rising edge
 * GPIO5: push button to GND, count every press (falling edge)
 * app_main prints both counters once per second.
 *
 * Both pins are in the GPIO0-31 interrupt group, so true edge interrupts
 * are NOT used (see errata comments below); edges are emulated with
 * level interrupts whose polarity is flipped after each one.
 */

#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "hal/gpio_ll.h"
#include "soc/gpio_struct.h"
#include "esp_timer.h"
#include "esp_attr.h"
#include "esp_err.h"
#include "esp_log.h"

#define FLOW_GPIO           GPIO_NUM_4
#define BUTTON_GPIO         GPIO_NUM_5

/* Button must have been released (high) at least this long before a new
 * low level is accepted as a press. Rejects contact bounce. */
#define BUTTON_DEBOUNCE_US  (30 * 1000)

static const char *TAG = "flow_button";

static gpio_dev_t *const s_gpio_hw = &GPIO;

/* Counters written only by the ISRs; 32-bit aligned reads are atomic. */
static volatile uint32_t s_flow_pulses   = 0;
static volatile uint32_t s_button_presses = 0;

/* Which level each pin is currently armed on. */
static volatile bool s_flow_armed_high;     /* true: waiting for HIGH (rising edge)   */
static volatile bool s_button_armed_low;    /* true: waiting for LOW  (press / falling) */

static volatile int64_t s_button_released_at_us = 0;

/*
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14):
 * GPIO4 and GPIO5 share the GPIO0-31 interrupt group, where an
 * edge-triggered interrupt makes the group's interrupts unreliable.
 * Rising edge on GPIO4 is emulated: arm on HIGH level, count, re-arm on
 * LOW level, and ignore (do not count) the LOW-level interrupt that
 * follows except to re-arm HIGH level.
 */
static void IRAM_ATTR flow_isr(void *arg)
{
    (void)arg;
    if (s_flow_armed_high) {
        /* HIGH level reached: this is a rising edge. */
        s_flow_pulses++;
        s_flow_armed_high = false;
        gpio_ll_set_intr_type(s_gpio_hw, FLOW_GPIO, GPIO_INTR_LOW_LEVEL);
    } else {
        /* Extra interrupt from the LOW level: not counted, re-arm. */
        s_flow_armed_high = true;
        gpio_ll_set_intr_type(s_gpio_hw, FLOW_GPIO, GPIO_INTR_HIGH_LEVEL);
    }
}

/*
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14):
 * falling edge on GPIO5 is emulated: arm on LOW level, count the press,
 * re-arm on HIGH level, and ignore (do not count) the HIGH-level interrupt
 * that follows except to re-arm LOW level.
 */
static void IRAM_ATTR button_isr(void *arg)
{
    (void)arg;
    int64_t now = esp_timer_get_time();

    if (s_button_armed_low) {
        /* LOW level reached: button pressed (falling edge). Count it only
         * if the button had been stably released before (debounce). */
        if ((now - s_button_released_at_us) >= BUTTON_DEBOUNCE_US) {
            s_button_presses++;
        }
        s_button_armed_low = false;
        gpio_ll_set_intr_type(s_gpio_hw, BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Extra interrupt from the HIGH level: released, not counted. */
        s_button_released_at_us = now;
        s_button_armed_low = true;
        gpio_ll_set_intr_type(s_gpio_hw, BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

static void gpio_init_inputs(void)
{
    /*
     * Pull-ups are set through gpio_config(). GPIO4 is also RTC_GPIO10:
     * espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs
     * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.6)
     * says the digital GPIO pull bits do nothing on such pads; the ESP-IDF
     * GPIO driver (since v2.1) already routes the pull setting through the
     * RTC_GPIO registers, so the driver default is kept here.
     *
     * Interrupts stay disabled during configuration; the real level type
     * is chosen below from the current pin state.
     */
    const gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << FLOW_GPIO) | (1ULL << BUTTON_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    /* Let the pull-ups settle before sampling the initial levels. */
    vTaskDelay(pdMS_TO_TICKS(10));

    /*
     * Arm each pin on the level opposite to its current state, so a level
     * already present at start-up is not counted as an edge.
     * (Level types only -> errata GPIO-3.14 workaround, see ISRs.)
     */
    s_flow_armed_high = (gpio_get_level(FLOW_GPIO) == 0);
    ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO,
        s_flow_armed_high ? GPIO_INTR_HIGH_LEVEL : GPIO_INTR_LOW_LEVEL));

    s_button_armed_low = (gpio_get_level(BUTTON_GPIO) == 1);
    s_button_released_at_us = esp_timer_get_time();
    ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO,
        s_button_armed_low ? GPIO_INTR_LOW_LEVEL : GPIO_INTR_HIGH_LEVEL));

    /* Per-pin ISR dispatch through the shared GPIO interrupt. */
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(FLOW_GPIO, flow_isr, NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));

    ESP_ERROR_CHECK(gpio_intr_enable(FLOW_GPIO));
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

void app_main(void)
{
    gpio_init_inputs();
    ESP_LOGI(TAG, "Counting flow pulses on GPIO%d and button presses on GPIO%d",
             FLOW_GPIO, BUTTON_GPIO);

    TickType_t last_wake = xTaskGetTickCount();
    while (true) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));

        uint32_t pulses  = s_flow_pulses;
        uint32_t presses = s_button_presses;

        printf("flow pulses: %lu, button presses: %lu\n",
               (unsigned long)pulses, (unsigned long)presses);
    }
}
```
