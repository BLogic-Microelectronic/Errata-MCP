# ESP32 (rev v3.1): flow-sensor pulses on GPIO4 + button on GPIO5, errata-aware

## Which erratum matters here

The ESP32 errata list a GPIO interrupt problem that is **not fixed in any revision, v3.0/v3.1 included**:

> When several GPIOs are set up for **edge-triggered** interrupts, an edge can be lost. If an edge
> arrives on one pin while the GPIO interrupt status is being read/cleared for another pin, that edge
> may never be reported.

This request is exactly that case: two pins (GPIO4 and GPIO5), both on edge interrupts. A flow sensor
can produce hundreds of pulses per second, so losing edges whenever the button is pressed (or simply
from the two pins racing each other) is a real risk.

The workaround the errata give is to **use level-triggered interrupts instead of edge-triggered
ones**. A level interrupt stays asserted for as long as the pin is at that level, so it cannot be
"missed" the way a single edge can. This code builds the edge detection from level interrupts:

- **Flow sensor (GPIO4):** first armed for `HIGH_LEVEL`. When it fires, a rising edge has happened, so
  the pulse is counted and the pin is re-armed for `LOW_LEVEL`. When `LOW_LEVEL` fires, the pin is
  re-armed for `HIGH_LEVEL` again. That gives exactly one count per rising edge.
- **Button (GPIO5, active low):** armed for `LOW_LEVEL` (the press, a falling edge). It then switches
  to `HIGH_LEVEL` (the release) and back again. A press is counted only if the pin had stayed high for
  at least 30 ms first. This filters out contact bounce on both press and release.
- The ISRs switch the trigger type with `gpio_ll_set_intr_type()`. This is an inline register write,
  so it is cheap and safe to call inside an ISR, and the interrupt never has to be disabled.
- At start-up the current pin level decides which level each pin is first armed for. This stops an
  idle-high flow line, or a button held down at boot, from producing a phantom count.

Other ESP32 errata checked:

- **GPIO36/GPIO39 spurious interrupts:** these pins can raise false interrupts when the ADC or Wi-Fi is
  used. GPIO4 and GPIO5 are not affected.
- **GPIO5 is a strapping pin:** it sets SDIO slave timing at reset. It is fine for a button, but don't
  hold the button down during reset. The internal pull-up is enabled.

Hardware notes:

- Most Hall-effect flow sensors (for example the YF-S201) are open-collector, so the internal pull-up is
  enabled on GPIO4. If your sensor outputs 5 V, add a level shifter or a divider, because ESP32 pins
  are 3.3 V only.
- At very high pulse rates (tens of kHz), the hardware PCNT peripheral is the better choice for
  counting. Up to a few kHz, this interrupt approach is fine.

## main.c

```c
/*
 * ESP-IDF v5.x, ESP32 (chip revision v3.1)
 *
 * GPIO4: flow sensor, count every rising edge
 * GPIO5: push button to GND (active low), count every press
 *
 * ESP32 erratum: GPIO edge interrupts on several pins can lose edges
 * (not fixed in any revision). Workaround applied: level-triggered
 * interrupts whose polarity is flipped inside the ISR, emulating edges.
 */

#include <stdio.h>
#include <stdbool.h>
#include <inttypes.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "hal/gpio_ll.h"      /* gpio_ll_set_intr_type(), gpio_ll_get_level() */
#include "soc/gpio_struct.h"  /* GPIO hardware register struct */
#include "esp_timer.h"
#include "esp_attr.h"
#include "esp_err.h"

#define FLOW_GPIO            GPIO_NUM_4
#define BUTTON_GPIO          GPIO_NUM_5
#define BUTTON_DEBOUNCE_US   (30 * 1000)   /* pin must be high this long before a press counts */

/* Counters shared between the ISRs and app_main (32-bit reads/writes are atomic on Xtensa). */
static volatile uint32_t s_flow_pulses    = 0;
static volatile uint32_t s_button_presses = 0;

/* ISR state */
static volatile bool    s_flow_armed_high   = true;  /* true: waiting for HIGH (rising edge)  */
static volatile bool    s_button_armed_low  = true;  /* true: waiting for LOW  (press)        */
static volatile int64_t s_button_high_since = 0;     /* time (us) the button line last went high */

/* ---------------------------------------------------------------------- */
/* Flow sensor ISR: emulates a rising-edge interrupt with level interrupts */
/* ---------------------------------------------------------------------- */
static void IRAM_ATTR flow_isr(void *arg)
{
    (void)arg;

    if (s_flow_armed_high) {
        /* HIGH level seen after a LOW level -> one rising edge. The trigger
         * state is used here rather than the pin read back, so a very short
         * pulse that has already ended is still counted. */
        s_flow_pulses++;
        s_flow_armed_high = false;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_LOW_LEVEL);
    } else {
        /* LOW level seen -> re-arm for the next rising edge */
        s_flow_armed_high = true;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_HIGH_LEVEL);
    }
}

/* ---------------------------------------------------------------------- */
/* Button ISR: emulates a falling-edge interrupt with level interrupts     */
/* and debounces the contacts                                              */
/* ---------------------------------------------------------------------- */
static void IRAM_ATTR button_isr(void *arg)
{
    (void)arg;
    int64_t now = esp_timer_get_time();

    if (s_button_armed_low) {
        /* Falling edge (button pulled the line low). Count it only if the
         * line was stable high long enough before; bounce does not count. */
        if ((now - s_button_high_since) >= BUTTON_DEBOUNCE_US) {
            s_button_presses++;
        }
        s_button_armed_low = false;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Rising edge (release or bounce): remember when it went high */
        s_button_high_since = now;
        s_button_armed_low = true;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

/* ---------------------------------------------------------------------- */

static void gpio_inputs_init(void)
{
    /* Configure both pins as inputs with pull-ups, interrupts still disabled */
    const gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << FLOW_GPIO) | (1ULL << BUTTON_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    /* Per-pin ISR dispatch service (normal level-1 CPU interrupt) */
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(FLOW_GPIO,   flow_isr,   NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));

    /* Arm each pin according to its current level, so that an idle-high
     * flow line or a button held at boot does not create a phantom count. */
    if (gpio_get_level(FLOW_GPIO)) {
        s_flow_armed_high = false;                 /* already high: wait for LOW first */
        ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_LOW_LEVEL));
    } else {
        s_flow_armed_high = true;                  /* low: next HIGH is a rising edge */
        ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_HIGH_LEVEL));
    }

    if (gpio_get_level(BUTTON_GPIO)) {
        s_button_armed_low  = true;                /* released: wait for a press */
        s_button_high_since = esp_timer_get_time() - BUTTON_DEBOUNCE_US;
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_LOW_LEVEL));
    } else {
        s_button_armed_low = false;                /* held at boot: wait for release first */
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL));
    }

    ESP_ERROR_CHECK(gpio_intr_enable(FLOW_GPIO));
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

void app_main(void)
{
    gpio_inputs_init();

    printf("Flow sensor on GPIO%d, button on GPIO%d (level-IRQ edge emulation, ESP32 errata workaround)\n",
           FLOW_GPIO, BUTTON_GPIO);

    TickType_t last_wake = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));

        uint32_t pulses  = s_flow_pulses;     /* atomic 32-bit reads */
        uint32_t presses = s_button_presses;

        printf("flow pulses: %" PRIu32 "  button presses: %" PRIu32 "\n", pulses, presses);
    }
}
```
