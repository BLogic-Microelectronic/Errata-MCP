# ESP32 (rev v3.1): ADC1_CH6 battery reading + GPIO36 button counter

## The silicon erratum that matters here

ESP32 errata, "GPIO36 and GPIO39 glitch": on **every** ESP32 revision, including
v3.0/v3.1, powering up the SAR ADC (ADC1 or ADC2), or the RTC/Wi-Fi/BT power
domains during sleep, briefly pulls the inputs of **GPIO36 (SENSOR_VP) and GPIO39
(SENSOR_VN)** low for about **80 ns**. With the adc_oneshot driver the SAR ADC is
powered up for each conversion. So a falling-edge interrupt on GPIO36 would fire once
per ADC read (once a second here), even when no one presses the button. ESP-IDF's
own GPIO documentation says not to use interrupts on GPIO36/39 while the ADC is in use.

**Best fix (hardware):** put the button on a pin that does not have this problem,
such as GPIO32/33/25/26/27, and the problem goes away.

**If the board must stay on GPIO36** (as asked), the code below works around the
erratum in firmware:

1. **Glitch rejection in the ISR (interrupt service routine).** The glitch lasts only
   about 80 ns. Getting into the ISR takes a few microseconds, so by the time the ISR
   reads the pin, a glitch has already ended and the pin reads high again. A real
   press keeps the pin low. So the ISR counts an edge only if `gpio_get_level()` still
   reads 0. Rejected glitches are counted separately so you can see the erratum
   happening.
2. **Debounce.** After an accepted press, further edges are ignored for 50 ms. This
   handles mechanical contact bounce and any glitch that lines up with a real press.

## Other hardware notes

- GPIO36 is **input-only and has no internal pull-up or pull-down**. You need an
  **external pull-up** (for example 10 kΩ to 3.3 V). The button pulls the pin to GND.
- ADC1 channel 6 is **GPIO34**. A battery above about 3.1 V needs a resistor
  divider. The code assumes a 1:2 divider (`BATT_DIVIDER_RATIO = 2.0`); change it to
  match your board.
- `ADC_ATTEN_DB_12` (the 12 dB input attenuation, which sets the usable range to
  about 0.15–3.1 V on ESP32) is the name used from ESP-IDF v5.2 on. On v5.0/v5.1,
  use `ADC_ATTEN_DB_11`.
- Calibration on the original ESP32 uses the **line-fitting** scheme, which relies on
  eFuse Vref/Two-Point values. If calibration cannot be set up, the code falls back
  to an approximate conversion from the raw reading.

## main.c

```c
/*
 * ESP32 (chip rev v3.1), ESP-IDF v5.x
 *
 * - Battery voltage on ADC1 channel 6 (GPIO34), adc_oneshot driver, once per second.
 * - Push button on GPIO36 (active low, EXTERNAL pull-up required: GPIO36 has no
 *   internal pulls), counted with a falling-edge GPIO interrupt.
 *
 * Silicon erratum (all ESP32 revisions incl. v3.x): powering up the SAR ADC
 * pulls GPIO36/GPIO39 low for ~80 ns, which produces a false falling edge on
 * every ADC conversion. Workaround below: the ISR re-reads the pin level and
 * only accepts the edge if the pin is still low (the glitch is long gone by the
 * time the ISR runs), plus a 50 ms debounce lockout.
 * Preferred fix if hardware can change: move the button off GPIO36/39.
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
#include "esp_attr.h"

static const char *TAG = "batt_btn";

/* ---------------- Configuration ---------------- */
#define BUTTON_GPIO             GPIO_NUM_36          /* SENSOR_VP, input-only, no pulls   */
#define BATT_ADC_UNIT           ADC_UNIT_1
#define BATT_ADC_CHANNEL        ADC_CHANNEL_6        /* ADC1_CH6 = GPIO34                 */
#define BATT_ADC_ATTEN          ADC_ATTEN_DB_12      /* use ADC_ATTEN_DB_11 on IDF < 5.2  */
#define BATT_ADC_BITWIDTH       ADC_BITWIDTH_12
#define BATT_DIVIDER_RATIO      2.0f                 /* Vbat = Vpin * ratio (adjust)      */
#define ADC_SAMPLES             16                   /* averaging to reduce noise         */
#define DEBOUNCE_US             (50 * 1000)          /* 50 ms debounce lockout            */

/* ---------------- Button state (written only in ISR) ---------------- */
static volatile uint32_t s_press_count   = 0;   /* accepted presses                   */
static volatile uint32_t s_glitch_count  = 0;   /* edges rejected as GPIO36 glitches  */
static volatile int64_t  s_last_press_us = 0;

/*
 * Falling-edge ISR.
 * Installed without ESP_INTR_FLAG_IRAM, so calling gpio_get_level() (not
 * IRAM-resident by default) is safe here.
 */
static void IRAM_ATTR button_isr_handler(void *arg)
{
    (void)arg;

    /* Erratum workaround: the ADC power-up glitch on GPIO36 lasts ~80 ns.
     * ISR entry latency is several microseconds, so if the pin already reads
     * high again, this edge was the glitch, not a press. */
    if (gpio_get_level(BUTTON_GPIO) != 0) {
        s_glitch_count++;
        return;
    }

    /* Debounce: ignore edges within DEBOUNCE_US of the last accepted press. */
    int64_t now = esp_timer_get_time();
    if ((now - s_last_press_us) < DEBOUNCE_US) {
        return;
    }
    s_last_press_us = now;
    s_press_count++;
}

static void button_init(void)
{
    gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,    /* GPIO36 has no internal pull-up  */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,  /* -> external pull-up required    */
        .intr_type    = GPIO_INTR_NEGEDGE,      /* falling edge = press            */
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));

    /* Flags 0: ISR not placed in IRAM-only mode (see handler comment). */
    ESP_ERROR_CHECK(gpio_install_isr_service(0));
    ESP_ERROR_CHECK(gpio_isr_handler_add(BUTTON_GPIO, button_isr_handler, NULL));
}

/* ---------------- ADC ---------------- */
static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t         s_cali_handle = NULL;
static bool                      s_cali_ok = false;

static bool adc_calibration_init(void)
{
#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
    adc_cali_line_fitting_config_t cali_cfg = {
        .unit_id  = BATT_ADC_UNIT,
        .atten    = BATT_ADC_ATTEN,
        .bitwidth = BATT_ADC_BITWIDTH,
    };
    esp_err_t ret = adc_cali_create_scheme_line_fitting(&cali_cfg, &s_cali_handle);
    if (ret == ESP_OK) {
        ESP_LOGI(TAG, "ADC calibration: line fitting");
        return true;
    }
    ESP_LOGW(TAG, "ADC calibration not available (%s), using raw estimate",
             esp_err_to_name(ret));
#endif
    return false;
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

    s_cali_ok = adc_calibration_init();
}

/* Returns battery voltage in millivolts (after divider correction), or -1. */
static int read_battery_mv(int *raw_avg_out)
{
    int32_t sum = 0;
    int valid = 0;

    for (int i = 0; i < ADC_SAMPLES; i++) {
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
        /* Rough fallback: ~3100 mV full scale at 12 dB attenuation. */
        pin_mv = (raw_avg * 3100) / 4095;
    }

    return (int)(pin_mv * BATT_DIVIDER_RATIO);
}

/* ---------------- app_main ---------------- */
void app_main(void)
{
    adc_init();
    button_init();

    ESP_LOGI(TAG, "Started: battery on ADC1_CH6 (GPIO34), button on GPIO36");

    TickType_t last_wake = xTaskGetTickCount();

    while (1) {
        int raw = 0;
        int batt_mv = read_battery_mv(&raw);

        /* 32-bit aligned loads are atomic on Xtensa; ISR is the only writer. */
        uint32_t presses  = s_press_count;
        uint32_t glitches = s_glitch_count;

        if (batt_mv >= 0) {
            printf("Battery: %d.%03d V (raw %d) | Button presses: %lu | "
                   "rejected GPIO36 glitches: %lu\n",
                   batt_mv / 1000, batt_mv % 1000, raw,
                   (unsigned long)presses, (unsigned long)glitches);
        } else {
            printf("Battery: read error | Button presses: %lu | "
                   "rejected GPIO36 glitches: %lu\n",
                   (unsigned long)presses, (unsigned long)glitches);
        }

        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));
    }
}
```

`main/CMakeLists.txt` needs the components `esp_adc`, `driver` (or `esp_driver_gpio`
on v5.3+) and `esp_timer`. A plain `idf_component_register(SRCS "main.c" INCLUDE_DIRS ".")`
also works, because those components are already in the default build.
