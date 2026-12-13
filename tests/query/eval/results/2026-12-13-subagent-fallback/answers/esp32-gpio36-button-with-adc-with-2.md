# ESP32 (rev v3.1): battery ADC on ADC1_CH6 + button counter on GPIO36

## Errata that apply to this design (from errata-guard, ESP32 errata doc rev v3.1, 2026-10-21)

1. **GPIO-3.11 – `espressif-esp32-gpio-gpio36-39-glitch-on-adc-power`** (all revisions, v3.1 included, no fix).
   Every time SAR ADC1/ADC2 is powered on, the inputs of GPIO36 and GPIO39 read low for about 80 ns.
   In ESP-IDF v5 the `adc_oneshot` driver powers the SAR ADC up for each `adc_oneshot_read()`, so a
   button on GPIO36 would pick up a false "press" about once per second, exactly when the battery is measured.
   This is the main problem in this design. The code handles it in two ways:
   - The GPIO36 interrupt is disabled around `adc_oneshot_new_unit()` and every `adc_oneshot_read()`. Any
     status bit latched during the read is cleared before the interrupt is enabled again.
   - The ISR reads the pin again. An 80 ns glitch is over long before the ISR runs, so if the pin is
     already high again, the interrupt is ignored.
2. **GPIO-3.14 – `espressif-esp32-gpio-edge-interrupt-group-conflict`** (all revisions).
   An edge-triggered interrupt on a pin in a group (GPIO32–39 here) makes the other interrupts in that group
   unreliable. GPIO36 is in that group. A plain `GPIO_INTR_NEGEDGE` would work only as long as no other
   pin from GPIO32–39 ever uses an interrupt. The code follows the erratum's workaround instead: it emulates
   the falling edge with level interrupts. It waits for a **low level**, counts the press, then switches to
   **high level**. The interrupt that follows when the button is released only switches the type back to
   low level and is not counted. This also stops the interrupt from firing over and over while the button
   is held, and it works with a simple time-based debounce.
3. **GPIO-3.6 – `espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs`**: ESP-IDF's GPIO driver has handled
   this since v2.1, so nothing needs to be re-implemented. It doesn't matter here anyway, because
   GPIO34–39 have **no internal pull resistors** at all. The button needs an **external pull-up**
   (e.g. 10 kΩ to 3.3 V), with the button switching GPIO36 to GND.

Other notes:
- ADC1 channel 6 is **GPIO34**. The code assumes a 2:1 resistor divider from the battery
  (`BATTERY_DIVIDER_RATIO`). Change it to match your hardware.
- `ADC_ATTEN_DB_12` (about 0–3.1 V at the pin) is the IDF ≥ v5.1 name. On v5.0, use `ADC_ATTEN_DB_11`.
- Line-fitting calibration (eFuse Vref/Two-Point) is used when the chip supports it. Otherwise the code
  prints a rough uncalibrated value.
- The counter is a 32-bit `volatile` value. The ISR writes it and `app_main` reads it. 32-bit loads and
  stores are atomic on the ESP32.

```c
/*
 * main.c - ESP32 (silicon rev v3.1), ESP-IDF v5.x
 *
 *  - Battery voltage on ADC1 channel 6 (GPIO34) via adc_oneshot, once per second
 *  - Push button on GPIO36 (active low, EXTERNAL pull-up required: GPIO34-39
 *    have no internal pulls), presses counted from a GPIO interrupt
 *  - app_main prints voltage and press count
 *
 * Silicon errata handled (ESP32 Series SoC Errata, doc rev v3.1, 2026-10-21):
 *  - GPIO-3.11 espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
 *  - GPIO-3.14 espressif-esp32-gpio-edge-interrupt-group-conflict
 *  - GPIO-3.6  espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs (handled by IDF GPIO driver)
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
#include "soc/gpio_struct.h"

static const char *TAG = "batt_btn";

/* ---------- Configuration ---------- */
#define BATTERY_ADC_UNIT        ADC_UNIT_1
#define BATTERY_ADC_CHANNEL     ADC_CHANNEL_6       /* ADC1_CH6 = GPIO34 */
#define BATTERY_ADC_ATTEN       ADC_ATTEN_DB_12     /* use ADC_ATTEN_DB_11 on IDF v5.0 */
#define BATTERY_DIVIDER_RATIO   2.0f                /* Vbat = Vpin * ratio (e.g. 100k/100k divider) */

#define BUTTON_GPIO             GPIO_NUM_36         /* input-only, no internal pull resistors */
#define BUTTON_DEBOUNCE_US      30000               /* 30 ms */

/* ---------- Button state (shared ISR <-> task) ---------- */
static volatile uint32_t s_press_count = 0;
static volatile bool     s_waiting_for_press = true;   /* true: int type = LOW_LEVEL */
static volatile int64_t  s_last_transition_us = 0;

/*
 * Clear a possibly latched interrupt status bit of GPIO36.
 * GPIO32..39 status lives in the "status1" register, bit (gpio - 32).
 */
static inline void button_clear_pending_intr(void)
{
    GPIO.status1_w1tc.val = (1UL << (BUTTON_GPIO - 32));
}

/*
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14):
 * a falling edge is emulated with level interrupts. Wait for LOW level, count
 * the press, then switch to HIGH level. The following HIGH-level interrupt
 * (button released) is the "extra" interrupt that the erratum says to ignore:
 * it only re-arms LOW level and is not counted.
 */
static void button_isr_handler(void *arg)
{
    (void)arg;
    const int level = gpio_get_level(BUTTON_GPIO);
    const int64_t now = esp_timer_get_time();

    if (s_waiting_for_press) {
        /*
         * Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
         * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.11):
         * a SAR ADC power-on pulls GPIO36 low for ~80 ns. By the time this ISR
         * runs the glitch is over, so if the pin already reads high again this
         * was not a real press: ignore it. (A level interrupt is not re-raised
         * while the pin is high, so no interrupt storm results.)
         */
        if (level != 0) {
            return;
        }

        if ((now - s_last_transition_us) >= BUTTON_DEBOUNCE_US) {
            s_press_count++;
        }
        s_last_transition_us = now;

        /* Pressed: now wait for release (HIGH level). */
        s_waiting_for_press = false;
        gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        if (level == 0) {
            /* Still low (bounce): HIGH-level interrupt is no longer asserted. */
            return;
        }
        s_last_transition_us = now;

        /* Released: the erratum's "extra" interrupt, not counted. Re-arm LOW level. */
        s_waiting_for_press = true;
        gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

static void button_init(void)
{
    /*
     * GPIO-3.6 (espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs): pulls on RTC
     * pads are routed through RTC_GPIO registers by the IDF GPIO driver (>= v2.1),
     * nothing to do here. GPIO36 has no internal pull resistors anyway, so an
     * external pull-up (e.g. 10 kOhm to 3V3) is required.
     */
    const gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        /* Level instead of edge: see GPIO-3.14 workaround above. */
        .intr_type    = GPIO_INTR_LOW_LEVEL,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    /* If the button is already held at boot, wait for its release first. */
    if (gpio_get_level(BUTTON_GPIO) == 0) {
        s_waiting_for_press = false;
        ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL));
    }

    /* Keep the interrupt off until handler is registered. */
    ESP_ERROR_CHECK(gpio_intr_disable(BUTTON_GPIO));
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr_handler, NULL));
    button_clear_pending_intr();
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
}

/* ---------- ADC ---------- */
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t         s_cali_handle = NULL;
static bool                      s_cali_ok = false;

static bool adc_calibration_init(adc_unit_t unit, adc_atten_t atten, adc_cali_handle_t *out)
{
    esp_err_t ret = ESP_ERR_NOT_SUPPORTED;
    adc_cali_handle_t handle = NULL;

#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
    const adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id  = unit,
        .atten    = atten,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    ret = adc_cali_create_scheme_line_fitting(&cali_cfg, &handle);
#endif

    if (ret == ESP_OK) {
        *out = handle;
        ESP_LOGI(TAG, "ADC calibration: line fitting");
        return true;
    }
    ESP_LOGW(TAG, "ADC calibration not available (%s), using raw estimate",
             esp_err_to_name(ret));
    return false;
}

/*
 * Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.11):
 * ignore GPIO36 interrupts while the SAR ADC is being powered on. The
 * adc_oneshot driver powers SAR ADC1 up for each conversion, so the button
 * interrupt is masked around every read and any status latched during the
 * glitch is cleared before it is re-enabled.
 */
static esp_err_t battery_read_raw_guarded(int *raw)
{
    ESP_ERROR_CHECK(gpio_intr_disable(BUTTON_GPIO));
    esp_err_t err = adc_oneshot_read(s_adc_handle, BATTERY_ADC_CHANNEL, raw);
    button_clear_pending_intr();
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));
    return err;
}

static void battery_adc_init(void)
{
    const adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id  = BATTERY_ADC_UNIT,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));

    const adc_oneshot_chan_cfg_t chan_cfg = {
        .atten    = BATTERY_ADC_ATTEN,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle, BATTERY_ADC_CHANNEL, &chan_cfg));

    s_cali_ok = adc_calibration_init(BATTERY_ADC_UNIT, BATTERY_ADC_ATTEN, &s_cali_handle);
}

static float battery_read_volts(int *raw_out)
{
    int raw = 0;
    int pin_mv = 0;

    esp_err_t err = battery_read_raw_guarded(&raw);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "adc_oneshot_read failed: %s", esp_err_to_name(err));
        *raw_out = -1;
        return -1.0f;
    }
    *raw_out = raw;

    if (s_cali_ok) {
        ESP_ERROR_CHECK(adc_cali_raw_to_voltage(s_cali_handle, raw, &pin_mv));
    } else {
        /* Rough uncalibrated estimate: 12-bit, ~3100 mV full scale at 12 dB. */
        pin_mv = (raw * 3100) / 4095;
    }
    return (pin_mv / 1000.0f) * BATTERY_DIVIDER_RATIO;
}

/* ---------- Main ---------- */
void app_main(void)
{
    /*
     * Init ADC first (adc_oneshot_new_unit may power the SAR ADC), then the
     * button interrupt, so the GPIO-3.11 glitch during ADC init cannot be
     * counted as a press.
     */
    battery_adc_init();
    button_init();

    ESP_LOGI(TAG, "Running: battery on ADC1_CH6 (GPIO34), button on GPIO36");

    while (true) {
        int raw = 0;
        float vbat = battery_read_volts(&raw);
        uint32_t presses = s_press_count;   /* 32-bit read is atomic on ESP32 */

        if (vbat >= 0.0f) {
            printf("Battery: %.3f V (raw %d) | Button presses: %" PRIu32 "\n",
                   vbat, raw, presses);
        } else {
            printf("Battery: read error | Button presses: %" PRIu32 "\n", presses);
        }

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
```
