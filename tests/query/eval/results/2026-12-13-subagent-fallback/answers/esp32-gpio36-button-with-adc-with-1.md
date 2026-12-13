# ESP32 (rev v3.1): battery voltage on ADC1_CH6 + button counter on GPIO36

## What the code does

- **ADC:** ADC1 channel 6 is GPIO34. The code reads it once per second with the `adc_oneshot` driver at 12 dB attenuation. The raw value goes through the line-fitting calibration scheme, which is the only scheme the ESP32 has. `BATT_DIVIDER_RATIO` then scales the pin voltage back up to the battery voltage. Set it to match your resistor divider.
- **Button:** GPIO36 counts presses with a falling-edge interrupt. The ISR adds a 50 ms software debounce.
- **Output:** `app_main` prints the raw value, the pin voltage, the battery voltage and the press count every second.

## Silicon errata for ESP32 rev v3.1 (from errata-guard)

1. **espressif-esp32-gpio-gpio36-39-glitch-on-adc-power (GPIO-3.11). This one applies directly.** Each time SAR ADC1 is powered on, GPIO36 reads low for about 80 ns. In ESP-IDF v5, `adc_oneshot_read()` powers the SAR ADC on and off on every conversion, and the calibration setup can do the same. Without a workaround, each 1 s ADC read could produce a false falling edge, and the press count would go up once per second with nobody touching the button. The code handles this in three ways:
   - It sets up the ADC and calibration **before** it enables the GPIO36 interrupt.
   - It switches GPIO36 edge detection off (`GPIO_INTR_DISABLE`) for the length of every `adc_oneshot_read()` and switches it back to `GPIO_INTR_NEGEDGE` afterwards. With detection off, the glitch cannot latch an interrupt.
   - As a second safety net, the ISR checks that the pin really is low before it counts. An 80 ns glitch has already ended by the time the ISR runs.
2. **espressif-esp32-gpio-edge-interrupt-group-conflict (GPIO-3.14).** An edge interrupt on one pin of a group (here the GPIO32–39 group) makes the other interrupts in that group unreliable. The trigger condition is not met here, because GPIO36 is the only pin in its group with an interrupt. GPIO34 is used only as an ADC input. If you later add another interrupt on GPIO32–39, change the button to the level-interrupt emulation the erratum describes. A comment in the code marks this.
3. **espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs (GPIO-3.6).** On pads that are also RTC GPIOs, the pull resistors can only be switched through the RTC_GPIO registers. The ESP-IDF GPIO driver has done this for you since v2.1. It makes no difference here anyway, because GPIO34–39 have **no internal pull-up or pull-down at all**. GPIO36 therefore needs an **external pull-up**, for example 10 kΩ to 3.3 V, with the button wired between GPIO36 and GND.

Note: `ADC_ATTEN_DB_12` is the IDF ≥ v5.2 name. On v5.0/v5.1, use `ADC_ATTEN_DB_11`, which is the same setting.

```c
/*
 * main.c - ESP-IDF v5, ESP32 (silicon revision v3.1)
 *
 *  - Battery voltage on ADC1 channel 6 (GPIO34), read once per second with
 *    the adc_oneshot driver + line-fitting calibration.
 *  - Push button on GPIO36 (active low, EXTERNAL pull-up required: GPIO34-39
 *    have no internal pulls), presses counted with a falling-edge interrupt.
 *
 * Silicon errata considered (ESP32 Series SoC Errata v3.1, 2026-10-21):
 *  - espressif-esp32-gpio-gpio36-39-glitch-on-adc-power   (GPIO-3.11) -> worked around below
 *  - espressif-esp32-gpio-edge-interrupt-group-conflict   (GPIO-3.14) -> not triggered (see note)
 *  - espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs      (GPIO-3.6)  -> handled by ESP-IDF GPIO driver
 */

#include <stdio.h>
#include <stdbool.h>
#include <stdint.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "esp_err.h"

static const char *TAG = "batt_btn";

/* ---------------- Configuration ---------------- */
#define BATT_ADC_UNIT        ADC_UNIT_1
#define BATT_ADC_CHANNEL     ADC_CHANNEL_6        /* ADC1_CH6 = GPIO34            */
#define BATT_ADC_ATTEN       ADC_ATTEN_DB_12      /* ~150..2450 mV usable range;  *
                                                   * use ADC_ATTEN_DB_11 on IDF < v5.2 */
#define BATT_ADC_BITWIDTH    ADC_BITWIDTH_12
#define BATT_DIVIDER_RATIO   2.0f                 /* Vbat = Vpin * ratio (e.g. 100k/100k divider) */
#define BATT_SAMPLES         8                    /* simple averaging              */

#define BUTTON_GPIO          GPIO_NUM_36          /* input-only, no internal pulls */
#define BUTTON_DEBOUNCE_US   50000                /* 50 ms                         */

/* ---------------- Button state (shared with ISR) ---------------- */
static volatile uint32_t s_press_count = 0;
static volatile int64_t  s_last_press_us = 0;
static portMUX_TYPE      s_btn_mux = portMUX_INITIALIZER_UNLOCKED;

/* ---------------- ADC handles ---------------- */
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t         s_cali_handle = NULL;
static bool                      s_cali_ok = false;

/*
 * Falling-edge ISR for the button.
 * Registered without ESP_INTR_FLAG_IRAM, so it may call flash-resident
 * functions such as gpio_get_level().
 */
static void button_isr_handler(void *arg)
{
    (void)arg;

    /* Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
     * (esp-chip-errata-esp32 v3.1, GPIO-3.11), second line of defence:
     * the false low caused by SAR ADC power-on lasts only ~80 ns, so by the
     * time this ISR runs the pin is high again. Only count real presses. */
    if (gpio_get_level(BUTTON_GPIO) != 0) {
        return;
    }

    int64_t now = esp_timer_get_time();

    portENTER_CRITICAL_ISR(&s_btn_mux);
    if ((now - s_last_press_us) >= BUTTON_DEBOUNCE_US) {
        s_last_press_us = now;
        s_press_count++;
    }
    portEXIT_CRITICAL_ISR(&s_btn_mux);
}

static uint32_t button_get_count(void)
{
    uint32_t count;
    portENTER_CRITICAL(&s_btn_mux);
    count = s_press_count;
    portEXIT_CRITICAL(&s_btn_mux);
    return count;
}

static void button_init(void)
{
    /*
     * GPIO36 is in the GPIO32-39 interrupt group.
     * Note on espressif-esp32-gpio-edge-interrupt-group-conflict
     * (esp-chip-errata-esp32 v3.1, GPIO-3.14): an edge interrupt here blocks
     * other interrupts in the same group. GPIO36 is the ONLY interrupt pin in
     * GPIO32-39 in this design (GPIO34 is an ADC input only), so the erratum
     * is not triggered. If another interrupt is ever added on GPIO32-39,
     * replace the edge interrupt by the level-emulation workaround
     * (LOW_LEVEL, then flip to HIGH_LEVEL after servicing, ignore the extra IRQ).
     *
     * Pulls: GPIO34-39 have no internal pull resistors at all, so an external
     * pull-up (e.g. 10k to 3V3) is required. (Pull control on RTC pads is
     * otherwise handled by the IDF GPIO driver, see
     * espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs, GPIO-3.6.)
     */
    gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,    /* not available on GPIO36 */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_NEGEDGE,      /* button pulls the pin low */
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr_handler, NULL));
}

static void adc_init(void)
{
    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id  = BATT_ADC_UNIT,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));

    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten    = BATT_ADC_ATTEN,
        .bitwidth = BATT_ADC_BITWIDTH,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle, BATT_ADC_CHANNEL, &chan_cfg));

    /* ESP32 supports only the line-fitting calibration scheme. */
    adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id  = BATT_ADC_UNIT,
        .atten    = BATT_ADC_ATTEN,
        .bitwidth = BATT_ADC_BITWIDTH,
    };
    esp_err_t ret = adc_cali_create_scheme_line_fitting(&cali_cfg, &s_cali_handle);
    if (ret == ESP_OK) {
        s_cali_ok = true;
    } else {
        ESP_LOGW(TAG, "ADC calibration not available (%s), using raw estimate",
                 esp_err_to_name(ret));
    }
}

/*
 * One ADC conversion with the GPIO36 glitch workaround applied.
 *
 * Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
 * (esp-chip-errata-esp32 v3.1, GPIO-3.11): powering on SAR ADC1 pulls the
 * GPIO36 input low for ~80 ns. adc_oneshot_read() powers the SAR ADC on for
 * each conversion, which would create a false falling edge on the button
 * every time. Edge detection on GPIO36 is therefore switched off while the
 * ADC is powered/converting, so the glitch cannot latch an interrupt.
 */
static esp_err_t adc_read_raw_guarded(int *raw)
{
    ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_DISABLE));
    esp_err_t ret = adc_oneshot_read(s_adc_handle, BATT_ADC_CHANNEL, raw);
    ESP_ERROR_CHECK(gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_NEGEDGE));
    return ret;
}

/* Returns pin voltage in mV (averaged); raw average via out-parameter. */
static esp_err_t battery_read(int *raw_avg, int *pin_mv)
{
    int sum = 0;
    for (int i = 0; i < BATT_SAMPLES; i++) {
        int raw = 0;
        esp_err_t ret = adc_read_raw_guarded(&raw);
        if (ret != ESP_OK) {
            return ret;
        }
        sum += raw;
    }
    *raw_avg = sum / BATT_SAMPLES;

    if (s_cali_ok) {
        return adc_cali_raw_to_voltage(s_cali_handle, *raw_avg, pin_mv);
    }

    /* Rough fallback without eFuse calibration: 12 dB full scale ~3100 mV. */
    *pin_mv = (*raw_avg * 3100) / 4095;
    return ESP_OK;
}

void app_main(void)
{
    /* Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
     * (esp-chip-errata-esp32 v3.1, GPIO-3.11): bring up the ADC (and its
     * calibration) BEFORE the GPIO36 interrupt is enabled, so any SAR ADC
     * power-on during init cannot be counted as a button press. */
    adc_init();
    button_init();

    ESP_LOGI(TAG, "Started: battery on ADC1_CH6 (GPIO34), button on GPIO36");

    while (1) {
        int raw = 0, pin_mv = 0;
        esp_err_t ret = battery_read(&raw, &pin_mv);
        uint32_t presses = button_get_count();

        if (ret == ESP_OK) {
            float vbat = (pin_mv / 1000.0f) * BATT_DIVIDER_RATIO;
            printf("ADC raw=%4d  pin=%4d mV  battery=%.3f V  |  button presses=%lu\n",
                   raw, pin_mv, vbat, (unsigned long)presses);
        } else {
            printf("ADC read failed (%s)  |  button presses=%lu\n",
                   esp_err_to_name(ret), (unsigned long)presses);
        }

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
```
