# ESP32 (rev v3.1): flow-sensor pulses on GPIO4 + button on GPIO5 with GPIO interrupts

## Silicon erratum that matters here

The ESP32 Series SoC Errata lists a GPIO problem that has not been fixed in any
revision, v3.0/v3.1 included: **if more than one GPIO is configured for
edge-triggered interrupts, the GPIO peripheral may not raise interrupts
correctly, so some edges can be lost.** This design has exactly that setup:
a rising edge on GPIO4 and a falling edge on GPIO5. Moving to chip revision
v3.1 does not help.

The errata's workaround is to **use level-triggered interrupts instead of edge
interrupts**. The code below builds each edge out of two level interrupts:

| Pin | Armed for | When it fires | Then re-arm for |
|-----|-----------|---------------|-----------------|
| GPIO4 (flow) | HIGH level | count one rising edge | LOW level |
| GPIO4 (flow) | LOW level  | nothing to count | HIGH level |
| GPIO5 (button) | LOW level  | count one press (debounced) | HIGH level |
| GPIO5 (button) | HIGH level | note the release time | LOW level |

A level interrupt stays asserted for as long as the level is present, so it
cannot be "missed" the way an edge can. Each ISR switches its pin to the
opposite level with the inline, IRAM-safe `gpio_ll_set_intr_type()`. Because
the ISR service only clears a level interrupt's status bit *after* the handler
has run, a pin that has already changed state simply fires again. No transition
is lost.

Other notes:
- The second ESP32 GPIO erratum, spurious interrupts on GPIO36/GPIO39 when
  SAR ADC or Hall sensor functions run, does not affect GPIO4 or GPIO5.
- Each flow pulse costs two short interrupts. That is fine for typical hall flow
  sensors, which run at a few hundred Hz at most. For pulse rates in the tens of
  kHz, the PCNT (pulse counter) peripheral would be a better choice than any
  GPIO interrupt.
- GPIO5 is a strapping pin: it sets SDIO-slave timing and should be high at
  reset. If the button is held during reset, only that strap changes. Normal
  boot is not affected.
- Both pins get the internal pull-up. Many flow sensors have open-collector
  outputs, and the button pulls the pin low. A 5 V sensor output needs a level
  shifter or divider, because ESP32 pins are not 5 V tolerant.
- The default `main/CMakeLists.txt` (`idf_component_register(SRCS "main.c" INCLUDE_DIRS ".")`)
  is enough.

## main.c

```c
/*
 * ESP-IDF v5.x, ESP32 (chip revision v3.1)
 *
 * GPIO4: flow sensor, count every rising edge.
 * GPIO5: push button to GND (active low), count every press.
 *
 * ESP32 erratum (all revisions, incl. v3.1): with edge-triggered interrupts
 * on more than one GPIO, the GPIO peripheral may fail to raise some of them.
 * Workaround used here: only LEVEL interrupts are used. Each ISR re-arms its
 * pin for the opposite level, which turns two level interrupts into one edge
 * detector that cannot lose transitions.
 */

#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <inttypes.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "esp_attr.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "hal/gpio_ll.h"      /* gpio_ll_set_intr_type(): static inline, safe in IRAM ISR */
#include "soc/gpio_struct.h"  /* GPIO register block (gpio_dev_t GPIO) */

#define FLOW_GPIO            GPIO_NUM_4
#define BUTTON_GPIO          GPIO_NUM_5

/* Button must have been stably released this long before a press counts. */
#define BUTTON_DEBOUNCE_US   (30 * 1000)

static const char *TAG = "flow_btn";

/* Written only by the ISRs, read by app_main (32-bit reads are atomic). */
static volatile uint32_t s_pulse_count = 0;
static volatile uint32_t s_press_count = 0;

/* Per-pin state of the level-interrupt edge emulation (ISR-only after init). */
static volatile bool    s_flow_armed_high   = false; /* true: waiting for HIGH = next rising edge */
static volatile bool    s_btn_armed_low     = false; /* true: waiting for LOW  = next press      */
static volatile int64_t s_btn_last_release_us = 0;

/* ------------------------------------------------------------------------- */
/* ISRs (run from the GPIO ISR service, which is installed with IRAM flag)  */
/* ------------------------------------------------------------------------- */

static void IRAM_ATTR flow_isr(void *arg)
{
    (void)arg;

    if (s_flow_armed_high) {
        /* Line went LOW -> HIGH: one rising edge. */
        s_pulse_count++;
        s_flow_armed_high = false;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_LOW_LEVEL);
    } else {
        /* Line went back LOW: arm for the next rising edge. */
        s_flow_armed_high = true;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_HIGH_LEVEL);
    }
}

static void IRAM_ATTR button_isr(void *arg)
{
    (void)arg;
    const int64_t now = esp_timer_get_time();   /* IRAM-safe */

    if (s_btn_armed_low) {
        /* Line went HIGH -> LOW: button pressed (or a bounce). Count it only
         * if the line had been stably high for the debounce time. */
        if ((now - s_btn_last_release_us) >= BUTTON_DEBOUNCE_US) {
            s_press_count++;
        }
        s_btn_armed_low = false;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Line went LOW -> HIGH: released (or a bounce). Remember when. */
        s_btn_last_release_us = now;
        s_btn_armed_low = true;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

/* ------------------------------------------------------------------------- */
/* Setup                                                                     */
/* ------------------------------------------------------------------------- */

static void gpio_inputs_init(void)
{
    /* Configure both pins as inputs with pull-up, interrupts still off. */
    const gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << FLOW_GPIO) | (1ULL << BUTTON_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    /* Per-pin ISR service; handlers are IRAM_ATTR so they keep working
     * while flash cache is disabled. */
    ESP_ERROR_CHECK(gpio_install_isr_service(ESP_INTR_FLAG_IRAM));
    ESP_ERROR_CHECK(gpio_isr_handler_add(FLOW_GPIO, flow_isr, NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));

    /* Arm each pin for the level OPPOSITE to its current state, so that the
     * state at boot is not counted as an edge. LEVEL types only (erratum). */
    if (gpio_get_level(FLOW_GPIO)) {
        s_flow_armed_high = false;                 /* high now: wait for low first */
        ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_LOW_LEVEL));
    } else {
        s_flow_armed_high = true;                  /* low now: next high is a rising edge */
        ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_HIGH_LEVEL));
    }

    if (gpio_get_level(BUTTON_GPIO)) {
        s_btn_armed_low = true;                    /* released: next low is a press */
        s_btn_last_release_us = esp_timer_get_time();
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_LOW_LEVEL));
    } else {
        s_btn_armed_low = false;                   /* held at boot: wait for release */
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL));
    }

    ESP_ERROR_CHECK(gpio_intr_enable(FLOW_GPIO));
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

/* ------------------------------------------------------------------------- */

void app_main(void)
{
    gpio_inputs_init();
    ESP_LOGI(TAG, "Counting rising edges on GPIO%d and presses on GPIO%d "
                  "(level-interrupt edge emulation, ESP32 GPIO erratum workaround)",
             FLOW_GPIO, BUTTON_GPIO);

    uint32_t last_pulses = 0;
    TickType_t last_wake = xTaskGetTickCount();

    while (1) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));

        const uint32_t pulses  = s_pulse_count;
        const uint32_t presses = s_press_count;
        const uint32_t pulses_last_second = pulses - last_pulses;  /* wrap-safe */
        last_pulses = pulses;

        printf("pulses: %" PRIu32 " (last 1 s: %" PRIu32 " Hz), button presses: %" PRIu32 "\n",
               pulses, pulses_last_second, presses);
    }
}
```
