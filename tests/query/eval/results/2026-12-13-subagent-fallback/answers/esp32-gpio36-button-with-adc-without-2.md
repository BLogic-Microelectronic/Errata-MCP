# ESP32 (rev v3.1): battery ADC on ADC1_CH6 + button interrupt on GPIO36

## Silicon erratum that affects this design

**ESP32 erratum: "GPIO36 and GPIO39 inputs are pulled down for about 80 ns when certain RTC peripherals power on."** When the SAR ADC (ADC1 or ADC2) is powered up, and also when Wi-Fi/BT power-save switches the RF on, the inputs of GPIO36 (SENSOR_VP) and GPIO39 (SENSOR_VN) are pulled low for about 80 ns. An edge interrupt on those pins then fires with no real edge on the wire. Espressif has **not fixed this in any revision**, so v3.0 and v3.1 still have it.

In ESP-IDF v5, the `adc_oneshot` driver powers the SAR ADC up and down around each conversion. That means every `adc_oneshot_read()` can produce a spurious falling-edge interrupt on GPIO36. A naive ISR that does `count++` would count about one fake press per second.

**The best fix is to move the button to a pin that is not GPIO36 or GPIO39**, for example GPIO25 or GPIO32. If the board is already wired to GPIO36, the code below makes it work anyway, using the workarounds Espressif recommends:

1. **Mask the GPIO36 interrupt around every ADC read.** The code calls `gpio_intr_disable()` before `adc_oneshot_read()` and `gpio_intr_enable()` after it.
2. **Treat every interrupt as a hint, never as a count.** The ISR only wakes a task. That task waits a debounce time (30 ms) and then reads the pin level again. A real press holds the pin low for tens of milliseconds, but an 80 ns glitch is long over by then, so a glitch reads high and is thrown away. This also handles contact bounce and any glitch latched while the interrupt was masked. It also covers Wi-Fi power-save glitches if you enable Wi-Fi later.
3. The task waits for the button to be released before it re-arms. Any notifications that piled up meanwhile are discarded, so one physical press counts once.

## Other ESP32-specific points

- **ADC1 channel 6 is GPIO34.** ADC1 channel 0 is GPIO36 itself, so the button and the battery input do not share a pin.
- **GPIO34 to GPIO39 are input-only pins and have no internal pull-up or pull-down resistors.** The button on GPIO36 needs an **external pull-up**, for example 10 kΩ to 3.3 V. A small RC filter (for example 100 nF) also helps against glitches.
- The ESP32 ADC can measure at most about 3.1 V even at 12 dB attenuation. A Li-ion cell therefore needs a resistor divider; the code assumes 1:2 (`BATT_DIVIDER_RATIO`).
- The code uses the ESP32's line-fitting calibration scheme, based on eFuse Vref or Two Point values, to convert raw readings to mV. It falls back to an approximate raw-to-mV conversion if no calibration is available.
- `ADC_ATTEN_DB_11` was renamed to `ADC_ATTEN_DB_12` in IDF v5.2, so the code picks whichever one exists.

## main.c

```c
/*
 * ESP32 (chip rev v3.1), ESP-IDF v5.x
 *
 *  - Battery voltage on ADC1 channel 6 (GPIO34) through a resistor divider,
 *    read once per second with the adc_oneshot driver.
 *  - Push button on GPIO36 (active low, EXTERNAL pull-up required:
 *    GPIO34..39 have no internal pulls), presses counted from a
 *    falling-edge GPIO interrupt.
 *
 * Erratum: on all ESP32 revisions (v3.1 included), powering the SAR ADC
 * (and Wi-Fi/BT power-save) pulls GPIO36/GPIO39 low for ~80 ns, which
 * triggers spurious edge interrupts. Workaround used here:
 *   (a) GPIO36 interrupt is masked while an ADC conversion is running, and
 *   (b) the ISR only notifies a task, which debounces and re-checks the real
 *       pin level before counting. An 80 ns glitch can never pass (b).
 * If you can re-wire, move the button to a pin other than GPIO36/GPIO39.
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
#include "esp_idf_version.h"
#include "esp_attr.h"
#include "esp_err.h"
#include "esp_log.h"

/* ---------------- Configuration ---------------- */

#define BUTTON_GPIO            GPIO_NUM_36        /* SENSOR_VP, input-only, no internal pull */

#define BATT_ADC_UNIT          ADC_UNIT_1
#define BATT_ADC_CHANNEL       ADC_CHANNEL_6      /* ADC1_CH6 = GPIO34 on ESP32 */
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 2, 0)
#define BATT_ADC_ATTEN         ADC_ATTEN_DB_12    /* ~150..2450 mV usable (up to ~3.1 V) */
#else
#define BATT_ADC_ATTEN         ADC_ATTEN_DB_11    /* same setting, old name */
#endif
#define BATT_ADC_BITWIDTH      ADC_BITWIDTH_12
#define BATT_DIVIDER_RATIO     2.0f               /* Vbat = Vpin * ratio (e.g. 100k/100k) */

#define DEBOUNCE_MS            30                 /* press must still be low after this */
#define RELEASE_POLL_MS        10
#define RELEASE_STABLE_MS      30                 /* release must be high this long */
#define SAMPLE_PERIOD_MS       1000

static const char *TAG = "batt_btn";

/* ---------------- Shared state ---------------- */

static TaskHandle_t s_button_task = NULL;
/* Written only by button_task; 32-bit aligned reads are atomic on Xtensa. */
static volatile uint32_t s_press_count = 0;

/* ---------------- Button handling ---------------- */

/*
 * ISR: do NOT count here. Because of the GPIO36 erratum this edge may be a
 * phantom 80 ns pulse. Just wake the button task, which verifies the level.
 */
static void IRAM_ATTR button_isr(void *arg)
{
    BaseType_t higher_prio_woken = pdFALSE;
    vTaskNotifyGiveFromISR(s_button_task, &higher_prio_woken);
    if (higher_prio_woken) {
        portYIELD_FROM_ISR();
    }
}

static void button_task(void *arg)
{
    for (;;) {
        /* Wait for any falling-edge interrupt (real or phantom). */
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);

        /* Debounce, then check the real pin level. A real press keeps the
         * pin low for tens of ms; the ADC-power glitch lasts ~80 ns. */
        vTaskDelay(pdMS_TO_TICKS(DEBOUNCE_MS));
        if (gpio_get_level(BUTTON_GPIO) != 0) {
            continue;   /* glitch or bounce: pin is high again, ignore */
        }

        s_press_count++;

        /* Wait until the button has been released and stays released,
         * so one physical press is counted exactly once. */
        int high_ms = 0;
        while (high_ms < RELEASE_STABLE_MS) {
            vTaskDelay(pdMS_TO_TICKS(RELEASE_POLL_MS));
            if (gpio_get_level(BUTTON_GPIO) != 0) {
                high_ms += RELEASE_POLL_MS;
            } else {
                high_ms = 0;
            }
        }

        /* Drop notifications that came from bounce or ADC glitches
         * while we were handling this press. */
        ulTaskNotifyTake(pdTRUE, 0);
    }
}

static void button_init(void)
{
    const gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,    /* GPIO36 has no internal pull-up: use external */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_NEGEDGE,      /* falling edge = press */
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    /* Task must exist before the ISR can notify it. */
    BaseType_t ok = xTaskCreate(button_task, "button_task", 2560, NULL,
                                tskIDLE_PRIORITY + 5, &s_button_task);
    if (ok != pdPASS) {
        ESP_LOGE(TAG, "failed to create button task");
        abort();
    }

    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr, NULL));
}

/* ---------------- ADC handling ---------------- */

static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t s_cali_handle = NULL;
static bool s_cali_ok = false;

static bool adc_calibration_init(adc_unit_t unit, adc_atten_t atten,
                                 adc_cali_handle_t *out_handle)
{
    esp_err_t ret = ESP_FAIL;

#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED   /* the scheme available on ESP32 */
    const adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id  = unit,
        .atten    = atten,
        .bitwidth = BATT_ADC_BITWIDTH,
    };
    ret = adc_cali_create_scheme_line_fitting(&cali_cfg, out_handle);
#endif

    if (ret == ESP_OK) {
        ESP_LOGI(TAG, "ADC calibration: line fitting");
        return true;
    }
    if (ret == ESP_ERR_NOT_SUPPORTED) {
        ESP_LOGW(TAG, "eFuse calibration data not burnt, using raw estimate");
    } else {
        ESP_LOGW(TAG, "ADC calibration init failed (%s)", esp_err_to_name(ret));
    }
    *out_handle = NULL;
    return false;
}

static void battery_adc_init(void)
{
    const adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id  = BATT_ADC_UNIT,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));

    const adc_oneshot_chan_cfg_t chan_cfg = {
        .atten    = BATT_ADC_ATTEN,
        .bitwidth = BATT_ADC_BITWIDTH,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle, BATT_ADC_CHANNEL, &chan_cfg));

    s_cali_ok = adc_calibration_init(BATT_ADC_UNIT, BATT_ADC_ATTEN, &s_cali_handle);
}

/*
 * Reads the battery. The GPIO36 interrupt is masked during the conversion,
 * because powering the SAR ADC glitches GPIO36 low (ESP32 erratum).
 * Anything that still gets through is rejected by the level check in
 * button_task.
 */
static esp_err_t battery_read_mv(int *raw_out, int *pin_mv_out, int *batt_mv_out)
{
    int raw = 0;
    int pin_mv = 0;

    ESP_ERROR_CHECK(gpio_intr_disable(BUTTON_GPIO));
    esp_err_t err = adc_oneshot_read(s_adc_handle, BATT_ADC_CHANNEL, &raw);
    ESP_ERROR_CHECK(gpio_intr_enable(BUTTON_GPIO));

    if (err != ESP_OK) {
        return err;
    }

    if (s_cali_ok) {
        err = adc_cali_raw_to_voltage(s_cali_handle, raw, &pin_mv);
        if (err != ESP_OK) {
            return err;
        }
    } else {
        /* Rough, uncalibrated estimate for 12 dB attenuation (~3100 mV full scale). */
        pin_mv = (raw * 3100) / 4095;
    }

    *raw_out     = raw;
    *pin_mv_out  = pin_mv;
    *batt_mv_out = (int)((float)pin_mv * BATT_DIVIDER_RATIO + 0.5f);
    return ESP_OK;
}

/* ---------------- app_main ---------------- */

void app_main(void)
{
    battery_adc_init();
    button_init();

    ESP_LOGI(TAG, "Battery on ADC1_CH6 (GPIO34), button on GPIO36 (active low)");

    TickType_t last_wake = xTaskGetTickCount();
    for (;;) {
        int raw = 0, pin_mv = 0, batt_mv = 0;
        esp_err_t err = battery_read_mv(&raw, &pin_mv, &batt_mv);
        uint32_t presses = s_press_count;

        if (err == ESP_OK) {
            printf("Battery: %d.%03d V (pin %d mV, raw %d)%s | Button presses: %lu\n",
                   batt_mv / 1000, batt_mv % 1000, pin_mv, raw,
                   s_cali_ok ? "" : " [uncalibrated]",
                   (unsigned long)presses);
        } else {
            printf("Battery: read error (%s) | Button presses: %lu\n",
                   esp_err_to_name(err), (unsigned long)presses);
        }

        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(SAMPLE_PERIOD_MS));
    }
}
```

Notes:
- If you later enable Wi-Fi with modem sleep, the same GPIO36 glitch happens at times you cannot predict. Masking around the ADC read does not cover that, but the debounce-and-verify logic in `button_task` still rejects those glitches.
- The `main/CMakeLists.txt` needs `REQUIRES driver esp_adc` (or `PRIV_REQUIRES`) if your project does not pull in all components by default.
