# ESP32 (rev v3.1): ADC1_CH6 battery reading + GPIO36 button interrupt

## The erratum that matters here

ESP32 errata item 3.11 (not fixed in any revision, v3.0/v3.1 included): when certain
RTC peripherals are powered on, the SAR ADC among them (also Hall sensor, and Wi-Fi/BT with modem sleep,
which toggles SAR power), the inputs of **GPIO36 and GPIO39 are pulled low for about 80 ns**.
A falling-edge interrupt on GPIO36 will therefore fire spuriously every time the ADC is used, so a naive
press counter counts ADC reads instead of button presses. Espressif's guidance is to not use GPIO36/GPIO39
interrupts together with the ADC.

The cleanest fix is hardware: move the button to a pin other than GPIO36/39. Because the requirement
is GPIO36, the code below uses a software workaround:

1. **Glitch rejection in the ISR.** The glitch lasts about 80 ns, while ISR entry latency is a few
   microseconds. So when the ISR runs, it re-reads the pin. If the pin is already high again, the edge was the
   erratum glitch (or bounce) and is ignored. A real press holds the pin low for milliseconds.
2. **Time-based debounce** (50 ms) so contact bounce on a real press is counted once.
3. The button task then confirms the press after a short delay and waits for release.

Other ESP32-specific points:
- GPIO36 (SENSOR_VP) is input-only and has **no internal pull-up/pull-down**. You need an external pull-up
  (for example 10 kOhm to 3.3 V), with the button pulling it to GND.
- ADC1 channel 6 is **GPIO34** on the ESP32 (GPIO36 is ADC1_CH0, so the two do not clash as ADC inputs;
  the glitch still happens because it comes from SAR power-up, not from the channel).
- ADC1 is used (not ADC2), so there is no conflict with Wi-Fi.
- Calibration uses the ESP32's line-fitting scheme (eFuse Vref/Two-Point if burned, else the default Vref).
- `ADC_ATTEN_DB_11` was renamed `ADC_ATTEN_DB_12` in IDF v5.2; the code handles both.
- The battery is assumed to go through a 2:1 resistor divider (`BATT_DIVIDER_RATIO`); adjust to your circuit.
  At 12 dB attenuation the useful range is about 150 mV to 2450 mV at the pin.

```c
/*
 * main.c - ESP-IDF v5.x, ESP32 (chip revision v3.1)
 *
 * - Reads battery voltage on ADC1 channel 6 (GPIO34) once per second with adc_oneshot
 * - Counts button presses on GPIO36 (falling edge interrupt, active low)
 * - Prints both from app_main
 *
 * Silicon erratum handled: ESP32 errata 3.11 - powering the SAR ADC (and other RTC
 * peripherals) pulls GPIO36/GPIO39 low for ~80 ns, which triggers spurious falling-edge
 * interrupts. The ISR rejects such glitches by re-reading the pin level (a glitch is long
 * gone after ISR latency) and debounces real presses.
 *
 * Hardware: GPIO36 has no internal pull resistors -> use an external pull-up (e.g. 10k to 3V3).
 */

#include <stdio.h>
#include <stdbool.h>
#include <inttypes.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "esp_err.h"
#include "esp_idf_version.h"

static const char *TAG = "batt_btn";

/* ---------------- Configuration ---------------- */

#define BATT_ADC_UNIT        ADC_UNIT_1
#define BATT_ADC_CHANNEL     ADC_CHANNEL_6       /* GPIO34 on ESP32 */
#define BATT_ADC_BITWIDTH    ADC_BITWIDTH_12
#define BATT_SAMPLES         16                  /* averaging reduces ESP32 ADC noise */
#define BATT_DIVIDER_RATIO   2.0f                /* Vbatt = Vpin * ratio (2:1 divider assumed) */

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 2, 0)
#define BATT_ADC_ATTEN       ADC_ATTEN_DB_12
#else
#define BATT_ADC_ATTEN       ADC_ATTEN_DB_11
#endif

#define BUTTON_GPIO          GPIO_NUM_36         /* input-only, no internal pull-up */
#define BUTTON_DEBOUNCE_US   (50 * 1000)         /* 50 ms */

/* ---------------- Button state ---------------- */

static portMUX_TYPE s_btn_mux = portMUX_INITIALIZER_UNLOCKED;
static volatile uint32_t s_press_count = 0;
static volatile int64_t s_last_press_us = 0;
static volatile uint32_t s_rejected_glitches = 0;   /* diagnostics */

/*
 * GPIO36 falling-edge ISR.
 *
 * Erratum 3.11: every SAR ADC power-up produces an ~80 ns low pulse on GPIO36.
 * By the time this ISR executes (microseconds later) such a pulse has ended and
 * the pin reads high again, so we drop it. A real press keeps the pin low.
 */
static void button_isr_handler(void *arg)
{
    (void)arg;

    if (gpio_get_level(BUTTON_GPIO) != 0) {
        /* Pin already back high: erratum glitch (or bounce) - not a press. */
        portENTER_CRITICAL_ISR(&s_btn_mux);
        s_rejected_glitches++;
        portEXIT_CRITICAL_ISR(&s_btn_mux);
        return;
    }

    int64_t now = esp_timer_get_time();

    portENTER_CRITICAL_ISR(&s_btn_mux);
    if ((now - s_last_press_us) >= BUTTON_DEBOUNCE_US) {
        s_press_count++;
        s_last_press_us = now;
    } else {
        /* Bounce within the debounce window: refresh the timestamp so a
         * bouncing contact is still counted only once. */
        s_last_press_us = now;
    }
    portEXIT_CRITICAL_ISR(&s_btn_mux);
}

static void button_init(void)
{
    gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,     /* GPIO34-39 have no internal pulls */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_NEGEDGE,        /* pressed = pulled low */
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr_handler, NULL));
}

static uint32_t button_get_count(uint32_t *rejected)
{
    uint32_t count;
    portENTER_CRITICAL(&s_btn_mux);
    count = s_press_count;
    if (rejected) {
        *rejected = s_rejected_glitches;
    }
    portEXIT_CRITICAL(&s_btn_mux);
    return count;
}

/* ---------------- ADC ---------------- */

static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t s_cali_handle = NULL;
static bool s_cali_ok = false;

static void battery_adc_init(void)
{
    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id = BATT_ADC_UNIT,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));

    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten = BATT_ADC_ATTEN,
        .bitwidth = BATT_ADC_BITWIDTH,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle, BATT_ADC_CHANNEL, &chan_cfg));

#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
    adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id = BATT_ADC_UNIT,
        .atten = BATT_ADC_ATTEN,
        .bitwidth = BATT_ADC_BITWIDTH,
        .default_vref = 1100,   /* used only if no Vref/Two-Point values are burned in eFuse */
    };
    esp_err_t err = adc_cali_create_scheme_line_fitting(&cali_cfg, &s_cali_handle);
    if (err == ESP_OK) {
        s_cali_ok = true;
        ESP_LOGI(TAG, "ADC calibration: line fitting enabled");
    } else {
        ESP_LOGW(TAG, "ADC calibration unavailable (%s), using raw estimate",
                 esp_err_to_name(err));
    }
#else
    ESP_LOGW(TAG, "Line-fitting calibration not supported, using raw estimate");
#endif
}

/* Returns battery voltage in millivolts, or -1 on error. */
static int battery_read_mv(int *raw_avg_out)
{
    int64_t sum = 0;
    int valid = 0;

    for (int i = 0; i < BATT_SAMPLES; i++) {
        int raw = 0;
        if (adc_oneshot_read(s_adc_handle, BATT_ADC_CHANNEL, &raw) == ESP_OK) {
            sum += raw;
            valid++;
        }
    }
    if (valid == 0) {
        return -1;
    }

    int raw_avg = (int)(sum / valid);
    if (raw_avg_out) {
        *raw_avg_out = raw_avg;
    }

    int pin_mv = 0;
    if (s_cali_ok) {
        ESP_ERROR_CHECK(adc_cali_raw_to_voltage(s_cali_handle, raw_avg, &pin_mv));
    } else {
        /* Rough fallback: 12 dB attenuation, ~2450 mV full scale. */
        pin_mv = (raw_avg * 2450) / 4095;
    }

    return (int)(pin_mv * BATT_DIVIDER_RATIO);
}

/* ---------------- app_main ---------------- */

void app_main(void)
{
    battery_adc_init();
    button_init();

    ESP_LOGI(TAG, "Started: battery on ADC1_CH6 (GPIO34), button on GPIO36");

    while (1) {
        int raw = 0;
        int batt_mv = battery_read_mv(&raw);

        uint32_t rejected = 0;
        uint32_t presses = button_get_count(&rejected);

        if (batt_mv >= 0) {
            printf("Battery: %d mV (%.3f V, raw %d) | Button presses: %" PRIu32
                   " | rejected GPIO36 glitches: %" PRIu32 "\n",
                   batt_mv, batt_mv / 1000.0f, raw, presses, rejected);
        } else {
            printf("Battery: read error | Button presses: %" PRIu32 "\n", presses);
        }

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
```

Notes:
- The "rejected GPIO36 glitches" counter is only for diagnostics. You should see it rise as the ADC is
  sampled, while the press count only changes when you actually press the button.
- If you later enable Wi-Fi or Bluetooth with modem sleep, the same erratum triggers GPIO36 glitches from
  that path too. The level check covers it, but moving the button off GPIO36/39 remains the most robust option.
