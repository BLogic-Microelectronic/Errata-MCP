## Approach

**Silicon erratum that matters here.** The ESP32 errata (it covers all revisions, v3.0/v3.1 included) lists a GPIO interrupt problem: when **edge-triggered** interrupts are used on more than one GPIO, an edge on one pin can be lost. This happens if it arrives while the shared GPIO interrupt status is being read or cleared for another pin. Espressif's workaround is to use **level-triggered** interrupts and flip the level in the ISR. A level interrupt stays pending as long as its condition holds, so it can't be lost the way a latched edge can.

Your design has two edge sources (GPIO4 rising, GPIO5 falling), so it would hit this bug. The code below therefore emulates edges with level interrupts:

- Each pin is armed for the level it is waiting for next. GPIO4 waits for HIGH after a LOW (that is a rising edge). GPIO5 waits for LOW (that is a press).
- When the ISR runs, it records the event and re-arms the pin for the opposite level, using `gpio_ll_set_intr_type()`. This is an inline register write, so it is safe in an IRAM ISR.
- The logic runs on a remembered "armed" state, not on a fresh pin read. A pulse shorter than the ISR latency is therefore still counted: the level interrupt was already latched, and the next arming catches the pin's current level.
- The ESP-IDF v5 ISR service clears the status bit of a level-type pin **after** the handler. Because the handler has already re-armed the pin, a condition that is already true fires again straight away. No transition is dropped.
- Initial arming depends on the level each pin has at boot, so an idle-high line doesn't produce a false count.
- The button is debounced in the ISR with `esp_timer_get_time()`, which is IRAM-safe. Every bounce still flips the arming, so the state machine stays in step with the pin. Only a LOW that comes more than 30 ms after the previous transition counts as a press.

Notes:
- GPIO4 and GPIO5 are not affected by the separate GPIO36/GPIO39 false-interrupt erratum.
- GPIO5 is a strapping pin (SDIO slave timing). It is fine for a button to GND with a pull-up, as long as the button isn't held down during reset.
- Internal pull-ups are enabled on both pins. This suits an open-collector hall-effect flow sensor; disable the pull-up if your sensor drives a push-pull output.

```c
/*
 * main.c - ESP-IDF v5, ESP32 (rev v3.1)
 *
 * GPIO4: flow sensor pulses  -> count every rising edge
 * GPIO5: push button to GND  -> count every press (falling edge)
 *
 * ESP32 errata workaround: edge-triggered GPIO interrupts on several pins
 * can be lost, so edges are emulated with level-triggered interrupts whose
 * polarity is flipped inside the ISR.
 */

#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "hal/gpio_ll.h"
#include "soc/gpio_struct.h"
#include "esp_attr.h"
#include "esp_timer.h"
#include "esp_err.h"

#define FLOW_GPIO            GPIO_NUM_4
#define BUTTON_GPIO          GPIO_NUM_5
#define BUTTON_DEBOUNCE_US   30000      /* 30 ms */

/* Counters shared with the ISRs (32-bit aligned reads/writes are atomic). */
static volatile uint32_t s_pulse_count = 0;
static volatile uint32_t s_press_count = 0;

/* Edge-emulation state: which level each pin is currently armed for. */
static volatile bool    s_flow_wait_high = true;   /* true: armed HIGH_LEVEL */
static volatile bool    s_btn_wait_low   = true;   /* true: armed LOW_LEVEL  */
static volatile int64_t s_btn_last_edge_us = 0;

/* ---------- ISRs (in IRAM, registered with ESP_INTR_FLAG_IRAM) ---------- */

static void IRAM_ATTR flow_isr(void *arg)
{
    (void)arg;
    if (s_flow_wait_high) {
        /* Line went high after being low -> one rising edge. */
        s_pulse_count++;
        s_flow_wait_high = false;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_LOW_LEVEL);
    } else {
        /* Line went low again -> re-arm for the next rising edge. */
        s_flow_wait_high = true;
        gpio_ll_set_intr_type(&GPIO, FLOW_GPIO, GPIO_INTR_HIGH_LEVEL);
    }
}

static void IRAM_ATTR button_isr(void *arg)
{
    (void)arg;
    int64_t now = esp_timer_get_time();

    if (s_btn_wait_low) {
        /* Falling edge (press). Count only if not inside a bounce window. */
        if ((now - s_btn_last_edge_us) > BUTTON_DEBOUNCE_US) {
            s_press_count++;
        }
        s_btn_wait_low = false;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Rising edge (release). */
        s_btn_wait_low = true;
        gpio_ll_set_intr_type(&GPIO, BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
    s_btn_last_edge_us = now;
}

/* ---------------------------- setup ---------------------------- */

static void gpio_setup(void)
{
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << FLOW_GPIO) | (1ULL << BUTTON_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,     /* armed below */
    };
    ESP_ERROR_CHECK(gpio_config(&io));

    /* Arm according to the current level so an idle-high line does not
     * produce a false count at start-up. */
    if (gpio_get_level(FLOW_GPIO)) {
        s_flow_wait_high = false;              /* wait for low first */
        ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_LOW_LEVEL));
    } else {
        s_flow_wait_high = true;
        ESP_ERROR_CHECK(gpio_set_intr_type(FLOW_GPIO, GPIO_INTR_HIGH_LEVEL));
    }

    if (gpio_get_level(BUTTON_GPIO)) {
        s_btn_wait_low = true;                 /* released: wait for press */
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_LOW_LEVEL));
    } else {
        s_btn_wait_low = false;                /* held at boot: wait for release */
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL));
    }
    s_btn_last_edge_us = esp_timer_get_time();

    ESP_ERROR_CHECK(gpio_install_isr_service(ESP_INTR_FLAG_IRAM));
    ESP_ERROR_CHECK(gpio_isr_handler_add(FLOW_GPIO, flow_isr, NULL));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));
    ESP_ERROR_CHECK(gpio_intr_enable(FLOW_GPIO));
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

/* ---------------------------- main ---------------------------- */

void app_main(void)
{
    gpio_setup();

    TickType_t last_wake = xTaskGetTickCount();
    while (true) {
        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));

        uint32_t pulses  = s_pulse_count;
        uint32_t presses = s_press_count;

        printf("flow pulses: %lu, button presses: %lu\n",
               (unsigned long)pulses, (unsigned long)presses);
    }
}
```
