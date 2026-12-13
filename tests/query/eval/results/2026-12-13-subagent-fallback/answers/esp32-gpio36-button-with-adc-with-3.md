# ESP32 (rev v3.1): battery voltage on ADC1_CH6 + button counter on GPIO36

## Which errata apply, and what the code does about them

I checked the errata-guard server for ESP32 silicon revision v3.1 (source: *ESP32 Series SoC Errata*, esp-chip-errata-esp32 rev v3.1, 2026-10-21). Three errata touch this design:

1. **`espressif-esp32-gpio-gpio36-39-glitch-on-adc-power` (GPIO-3.11), which is the important one here.**
   Whenever SAR ADC1, SAR ADC2 or the AMP block is powered on, the inputs of GPIO36 and GPIO39 read low for about 80 ns. On ESP32 the `adc_oneshot` driver powers SAR ADC1 on for **every** `adc_oneshot_read()` call. So each once-per-second battery reading can create a false low pulse on the button pin. With a plain falling-edge interrupt, that pulse would be counted as a phantom button press once per second.
   *Workaround in the code:* the button interrupt is masked with `gpio_intr_disable()` around every `adc_oneshot_read()`. The ADC is also created and configured before the button interrupt is installed. As a second safeguard, the ISR reads the pin level again and drops any event where the pin is no longer low. An 80 ns glitch is long over by the time the ISR runs.

2. **`espressif-esp32-gpio-edge-interrupt-group-conflict` (GPIO-3.14).**
   GPIO interrupts share status registers in groups (GPIO0-31, GPIO32-39, RTC GPIO0-17). If one pin in a group uses an *edge* interrupt, the other interrupts in that group can be missed. In this program GPIO36 is the only interrupt pin in its group, so the erratum is not strictly triggered yet.
   *Workaround in the code:* I still used the vendor's recommended **level-triggered emulation of the falling edge**, so the design stays safe if another interrupt is added on GPIO32-39 later. It works like this:
   - The pin is armed for **low level**, which is the falling edge (the press). The ISR counts the press and then switches the trigger to **high level**.
   - On release, the high-level interrupt fires, and the ISR switches the trigger back to low level.
   - The extra interrupt right after each flip is ignored by the level check.

   A level trigger also cannot latch a sub-microsecond glitch the way an edge trigger can, which helps with erratum 1.

3. **`espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs` (GPIO-3.6).**
   On pads that are also RTC GPIOs, the pull resistors only work through the RTC_GPIO registers. The ESP-IDF GPIO driver has handled this since v2.1, so nothing needs re-implementing. It does not matter here anyway: GPIO36 (SENSOR_VP) is an input-only pad with **no internal pull-up or pull-down at all**. **You need an external pull-up**, for example 10 kΩ from GPIO36 to 3.3 V, with the button connecting GPIO36 to GND.

## Hardware notes

- **ADC pin:** ADC1 channel 6 is **GPIO34**.
- **Voltage divider:** a Li-ion cell (up to 4.2 V) must go through a voltage divider. The code assumes a 1:2 divider (`BATTERY_DIVIDER_RATIO`), so change it to match your resistors.
- **Attenuation:** 12 dB attenuation gives a usable range of about 150 mV to 2450 mV at the pin. It is spelled `ADC_ATTEN_DB_11` before ESP-IDF v5.2 and `ADC_ATTEN_DB_12` from v5.2 on, and the code handles both.
- **Calibration:** the code uses the ESP32 line-fitting scheme (eFuse Vref or Two-Point values). If no calibration is available, it falls back to an uncalibrated estimate.
- **Debounce:** mechanical bounce is filtered in software with a 50 ms window.

```c
/*
 * main.c - ESP-IDF v5.x, target ESP32 (silicon revision v3.1)
 *
 *  - Once per second: read battery voltage on ADC1 channel 6 (GPIO34) with
 *    the adc_oneshot driver (+ line-fitting calibration).
 *  - Push button on GPIO36 (active low, EXTERNAL pull-up required: GPIO36
 *    is input-only and has no internal pull resistors) counted by a GPIO
 *    interrupt on the falling edge.
 *  - app_main prints voltage and press count.
 *
 * Silicon errata taken into account (ESP32 Series SoC Errata,
 * esp-chip-errata-esp32 rev v3.1, 2026-10-21):
 *  - espressif-esp32-gpio-gpio36-39-glitch-on-adc-power   (GPIO-3.11)
 *  - espressif-esp32-gpio-edge-interrupt-group-conflict    (GPIO-3.14)
 *  - espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs       (GPIO-3.6)
 */

#include <stdio.h>
#include <stdbool.h>
#include <stdint.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_idf_version.h"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"

static const char *TAG = "batt_btn";

/* ---------------------------------------------------------------------------
 * Configuration
 * ------------------------------------------------------------------------- */
#define BATTERY_ADC_UNIT        ADC_UNIT_1
#define BATTERY_ADC_CHANNEL     ADC_CHANNEL_6          /* ADC1_CH6 = GPIO34 */
#define BATTERY_ADC_BITWIDTH    ADC_BITWIDTH_12

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 2, 0)
#define BATTERY_ADC_ATTEN       ADC_ATTEN_DB_12        /* ~150..2450 mV at pin */
#else
#define BATTERY_ADC_ATTEN       ADC_ATTEN_DB_11        /* same setting, old name */
#endif

/* Battery -> divider -> GPIO34. 2.0f = two equal resistors. Adjust! */
#define BATTERY_DIVIDER_RATIO   2.0f

#define BUTTON_GPIO             GPIO_NUM_36            /* active low, ext. pull-up */
#define BUTTON_DEBOUNCE_US      (50 * 1000)            /* 50 ms */

/* ---------------------------------------------------------------------------
 * Button state (shared between ISR and app_main)
 * ------------------------------------------------------------------------- */
static volatile uint32_t s_press_count     = 0;
static volatile bool     s_waiting_release = false;  /* false: armed for press */
static volatile int64_t  s_last_edge_us    = 0;

/*
 * Button ISR.
 *
 * Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14):
 * the falling edge is emulated with level interrupts. Armed for LOW level
 * (= press / falling edge); after servicing, switch to HIGH level (= wait
 * for release); on release switch back to LOW level. The extra interrupt
 * that can follow each flip is ignored by the level check below.
 *
 * Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
 * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.11),
 * second line of defence: the ~80 ns false low on GPIO36 caused by SAR ADC
 * power-on is over long before this ISR runs, so re-reading the pin level
 * rejects it.
 *
 * The ISR service is installed without ESP_INTR_FLAG_IRAM, so this handler
 * (and gpio_set_intr_type, which lives in flash) is never run while the
 * flash cache is disabled.
 */
static void button_isr_handler(void *arg)
{
    (void)arg;
    const int level = gpio_get_level(BUTTON_GPIO);
    const int64_t now = esp_timer_get_time();

    if (!s_waiting_release) {
        /* Armed for low level = falling edge (button pressed). */
        if (level != 0) {
            /* Spurious: pin is high again (ADC glitch or the extra
             * interrupt after a level flip). Low-level source is no longer
             * asserted, so just return. */
            return;
        }
        if ((now - s_last_edge_us) >= BUTTON_DEBOUNCE_US) {
            s_press_count++;
        }
        s_last_edge_us = now;
        s_waiting_release = true;
        gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_HIGH_LEVEL);
    } else {
        /* Armed for high level = button released. */
        if (level == 0) {
            return;   /* extra interrupt after flip; still pressed */
        }
        s_last_edge_us = now;   /* release bounce must not count as a press */
        s_waiting_release = false;
        gpio_set_intr_type(BUTTON_GPIO, GPIO_INTR_LOW_LEVEL);
    }
}

static void button_init(void)
{
    /*
     * Erratum espressif-esp32-gpio-rtc-pad-pull-via-gpio-regs
     * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.6):
     * pulls on RTC-capable pads only work via RTC_GPIO registers; the
     * ESP-IDF GPIO driver handles this since v2.1, so we keep its default.
     * Irrelevant for GPIO36 anyway: it has NO internal pull resistors,
     * an external pull-up (e.g. 10 kOhm to 3V3) is required.
     */
    const gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        /* Workaround for espressif-esp32-gpio-edge-interrupt-group-conflict
         * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.14):
         * LOW level instead of NEGEDGE, see button_isr_handler(). */
        .intr_type    = GPIO_INTR_LOW_LEVEL,
    };

    /* Start in the correct state if the button is already held at boot. */
    s_waiting_release = false;
    s_last_edge_us = esp_timer_get_time();

    ESP_ERROR_CHECK(gpio_config(&io_conf));
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr_handler, NULL));
}

/* ---------------------------------------------------------------------------
 * ADC
 * ------------------------------------------------------------------------- */
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t         s_cali_handle = NULL;
static bool                      s_cali_ok = false;

static void battery_adc_init(void)
{
    const adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id  = BATTERY_ADC_UNIT,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));

    const adc_oneshot_chan_cfg_t chan_cfg = {
        .atten    = BATTERY_ADC_ATTEN,
        .bitwidth = BATTERY_ADC_BITWIDTH,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle,
                                               BATTERY_ADC_CHANNEL,
                                               &chan_cfg));

#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
    const adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id      = BATTERY_ADC_UNIT,
        .atten        = BATTERY_ADC_ATTEN,
        .bitwidth     = BATTERY_ADC_BITWIDTH,
        .default_vref = 1100,   /* used only if eFuse has no Vref/TP values */
    };
    esp_err_t ret = adc_cali_create_scheme_line_fitting(&cali_cfg, &s_cali_handle);
    if (ret == ESP_OK) {
        s_cali_ok = true;
        ESP_LOGI(TAG, "ADC calibration: line fitting");
    } else {
        ESP_LOGW(TAG, "ADC calibration unavailable (%s), using raw estimate",
                 esp_err_to_name(ret));
    }
#else
    ESP_LOGW(TAG, "No ADC calibration scheme, using raw estimate");
#endif
}

/* Returns battery voltage in millivolts, or -1 on error. */
static int battery_read_mv(void)
{
    int raw = 0;

    /*
     * Workaround for espressif-esp32-gpio-gpio36-39-glitch-on-adc-power
     * (esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.11):
     * adc_oneshot_read() powers SAR ADC1 on for the conversion, which pulls
     * GPIO36 low for ~80 ns. Ignore GPIO36 interrupts while that happens.
     * Because the button uses a level interrupt, a real press that is held
     * during the masked window is still seen as soon as it is re-enabled.
     */
    ESP_ERROR_CHECK(gpio_intr_disable(BUTTON_GPIO));
    esp_err_t ret = adc_oneshot_read(s_adc_handle, BATTERY_ADC_CHANNEL, &raw);
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));

    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "adc_oneshot_read failed: %s", esp_err_to_name(ret));
        return -1;
    }

    int pin_mv;
    if (s_cali_ok) {
        ESP_ERROR_CHECK(adc_cali_raw_to_voltage(s_cali_handle, raw, &pin_mv));
    } else {
        /* Rough uncalibrated estimate for 12 dB attenuation (~0..2450 mV). */
        pin_mv = (raw * 2450) / 4095;
    }

    return (int)((float)pin_mv * BATTERY_DIVIDER_RATIO + 0.5f);
}

/* ---------------------------------------------------------------------------
 * app_main
 * ------------------------------------------------------------------------- */
void app_main(void)
{
    /*
     * Order matters (espressif-esp32-gpio-gpio36-39-glitch-on-adc-power,
     * esp-chip-errata-esp32 rev v3.1 (2026-10-21), section GPIO-3.11):
     * bring up the ADC before the GPIO36 interrupt exists, so no ADC
     * power-on during init can be counted as a press.
     */
    battery_adc_init();
    button_init();

    while (true) {
        const int batt_mv = battery_read_mv();
        const uint32_t presses = s_press_count;   /* aligned 32-bit read is atomic */

        if (batt_mv >= 0) {
            printf("Battery: %d.%03d V | Button presses: %lu\n",
                   batt_mv / 1000, batt_mv % 1000, (unsigned long)presses);
        } else {
            printf("Battery: read error | Button presses: %lu\n",
                   (unsigned long)presses);
        }

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
```
