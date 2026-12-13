# ESP32-C3 (v0.4): dual-channel ADC continuous sampling at 20 kHz, with the errata taken into account

## What the errata changes

**ADC2 is not usable on the ESP32-C3, in DMA mode or in oneshot mode.** This applies to every chip revision, v0.4 included. The ESP32-C3 Series SoC Errata lists ADC2 conversion results as unreliable: you get wrong or missing samples, and these get worse when ADC1 and ADC2 are used together through the shared digital controller. Because of this, ESP-IDF v5 refuses ADC2 in `adc_continuous` on the C3 by default (`adc_continuous_config()` fails for an ADC2 pattern entry). It also refuses ADC2 in `adc_oneshot`. Each driver has a hidden Kconfig escape hatch:

- `CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3`
- `CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3`

Espressif marks both as "not recommended". ADC2 is also shared with the Wi-Fi radio through an arbiter. So you cannot get correct ADC2 averages on this chip just by enabling the option.

**Fix used below:** wire the second signal to an ADC1 channel. The code uses ADC1 channel 1 (GPIO1). ADC1 then samples both inputs:

- ADC1 channel 0 (GPIO0)
- ADC1 channel 1 (GPIO1)

The pattern table makes the controller alternate between them. The total rate is 20 kHz, so each channel gets 10 kHz.

**Opt-in ADC2 path:** if you really must use ADC2 channel 0 (GPIO5), you can enable `CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3` (via `menuconfig` or `sdkconfig.defaults`). The code then switches to:

- ADC1 channel 0 plus ADC2 channel 0
- `ADC_CONV_ALTER_UNIT` (the controller alternates between the two units)

It also prints a warning at start-up. Expect bad samples in that mode, and do not run Wi-Fi at the same time.

## Other errata and driver details the code handles

- **Result format:** the C3 delivers results only in TYPE2 format, 4 bytes per sample. Each sample carries its own `unit` and `channel` fields.
- **Invalid samples:** the C3 DMA stream can contain entries with an out-of-range channel or unit. These are filtered out instead of being counted in the averages.
- **Calibration:** curve-fitting calibration (eFuse-based) is set up per unit if it is available, and readings are also printed in mV. If calibration is not available for a unit (for example ADC2), only the raw value is printed.
- **Buffer sizing:**
  - A frame of 256 conversions takes 12.8 ms at 20 kHz.
  - The driver's internal pool holds 2048 conversions (about 100 ms), so `app_main` never drops data.
  - If data is ever lost anyway, the overflow callback counts it and the count is printed.
- **Attenuation name:** `ADC_ATTEN_DB_12` exists since IDF v5.2. On v5.0/v5.1, use `ADC_ATTEN_DB_11` instead.

## main.c

```c
/*
 * ESP32-C3 (rev v0.4) - ESP-IDF v5.x
 * Continuous (DMA) ADC sampling, 20 kHz total, averages printed every 100 ms.
 *
 * Errata: ADC2 on ESP32-C3 gives unreliable results (DMA and oneshot), and the
 * IDF driver rejects it unless CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3=y.
 * Default build: signal A on ADC1_CH0 (GPIO0), signal B on ADC1_CH1 (GPIO1).
 * With the force option enabled: signal B on ADC2_CH0 (GPIO5), with a warning.
 */
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include <stdbool.h>
#include "sdkconfig.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_err.h"
#include "esp_timer.h"
#include "soc/soc_caps.h"
#include "esp_adc/adc_continuous.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"

static const char *TAG = "adc_dma";

/* ---------------- configuration ---------------- */
#define SAMPLE_FREQ_HZ      20000                       /* total, all channels */
#define REPORT_PERIOD_US    (100 * 1000)                /* 100 ms */
#define CONV_PER_FRAME      256                         /* 12.8 ms per frame @20 kHz */
#define FRAME_BYTES         (CONV_PER_FRAME * SOC_ADC_DIGI_RESULT_BYTES)
#define POOL_BYTES          (FRAME_BYTES * 8)           /* ~102 ms of buffering */
#define ADC_ATTEN           ADC_ATTEN_DB_12             /* use ADC_ATTEN_DB_11 on IDF < 5.2 */

#define SIG_A_UNIT          ADC_UNIT_1
#define SIG_A_CHAN          ADC_CHANNEL_0               /* GPIO0 */

#if CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3
  /* Explicitly forced: ADC2 in DMA mode (affected by silicon errata!) */
  #define SIG_B_UNIT        ADC_UNIT_2
  #define SIG_B_CHAN        ADC_CHANNEL_0               /* GPIO5 */
  #define CONV_MODE         ADC_CONV_ALTER_UNIT
#else
  /* Errata-safe default: second signal on another ADC1 channel */
  #define SIG_B_UNIT        ADC_UNIT_1
  #define SIG_B_CHAN        ADC_CHANNEL_1               /* GPIO1 */
  #define CONV_MODE         ADC_CONV_SINGLE_UNIT_1
#endif

/* ---------------- state ---------------- */
static volatile uint32_t s_overflows = 0;
static uint8_t s_buf[FRAME_BYTES];

static bool IRAM_ATTR on_pool_ovf(adc_continuous_handle_t handle,
                                  const adc_continuous_evt_data_t *edata,
                                  void *user_data)
{
    (void)handle; (void)edata; (void)user_data;
    s_overflows++;
    return false;   /* no task woken */
}

/* ---------------- calibration (optional) ---------------- */
static bool cali_init(adc_unit_t unit, adc_cali_handle_t *out)
{
    *out = NULL;
#if ADC_CALI_SCHEME_CURVE_FITTING_SUPPORTED
    adc_cali_curve_fitting_config_t cfg = {
        .unit_id  = unit,
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 1, 0)
        .chan     = (unit == SIG_A_UNIT) ? SIG_A_CHAN : SIG_B_CHAN,
#endif
        .atten    = ADC_ATTEN,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    esp_err_t err = adc_cali_create_scheme_curve_fitting(&cfg, out);
    if (err == ESP_OK) {
        return true;
    }
    ESP_LOGW(TAG, "ADC%d calibration not available (%s), printing raw only",
             (int)unit + 1, esp_err_to_name(err));
#endif
    return false;
}

/* ---------------- ADC setup ---------------- */
static adc_continuous_handle_t adc_setup(void)
{
    adc_continuous_handle_t handle = NULL;

    adc_continuous_handle_cfg_t hcfg = {
        .max_store_buf_size = POOL_BYTES,
        .conv_frame_size    = FRAME_BYTES,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&hcfg, &handle));

    adc_digi_pattern_config_t pattern[2] = {
        {
            .atten     = ADC_ATTEN,
            .channel   = SIG_A_CHAN,
            .unit      = SIG_A_UNIT,
            .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,
        },
        {
            .atten     = ADC_ATTEN,
            .channel   = SIG_B_CHAN,
            .unit      = SIG_B_UNIT,
            .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,
        },
    };

    adc_continuous_config_t cfg = {
        .pattern_num    = 2,
        .adc_pattern    = pattern,
        .sample_freq_hz = SAMPLE_FREQ_HZ,          /* total over both entries */
        .conv_mode      = CONV_MODE,
        .format         = ADC_DIGI_OUTPUT_FORMAT_TYPE2,   /* only format on C3 */
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &cfg));

    adc_continuous_evt_cbs_t cbs = {
        .on_pool_ovf = on_pool_ovf,
    };
    ESP_ERROR_CHECK(adc_continuous_register_event_callbacks(handle, &cbs, NULL));

    ESP_ERROR_CHECK(adc_continuous_start(handle));
    return handle;
}

/* ---------------- main ---------------- */
void app_main(void)
{
#if CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3
    ESP_LOGW(TAG, "ADC2 forced in DMA mode: ESP32-C3 errata says ADC2 results "
                  "are unreliable. Do not use Wi-Fi concurrently.");
#else
    ESP_LOGI(TAG, "ESP32-C3 errata: ADC2 avoided; sampling ADC1_CH0 (GPIO0) "
                  "and ADC1_CH1 (GPIO1) instead of ADC2_CH0.");
#endif

    adc_cali_handle_t cali_a = NULL, cali_b = NULL;
    bool have_cali_a = cali_init(SIG_A_UNIT, &cali_a);
    bool have_cali_b = (SIG_B_UNIT == SIG_A_UNIT && have_cali_a && cali_a)
                       ? (cali_b = cali_a, true)
                       : cali_init(SIG_B_UNIT, &cali_b);

    adc_continuous_handle_t adc = adc_setup();

    uint64_t sum_a = 0, sum_b = 0;
    uint32_t cnt_a = 0, cnt_b = 0, invalid = 0;
    int64_t next_report = esp_timer_get_time() + REPORT_PERIOD_US;

    while (1) {
        uint32_t got = 0;
        esp_err_t err = adc_continuous_read(adc, s_buf, sizeof(s_buf), &got,
                                            pdMS_TO_TICKS(20));
        if (err == ESP_OK) {
            for (uint32_t i = 0; i + SOC_ADC_DIGI_RESULT_BYTES <= got;
                 i += SOC_ADC_DIGI_RESULT_BYTES) {
                const adc_digi_output_data_t *p = (const adc_digi_output_data_t *)&s_buf[i];
                adc_unit_t unit = (p->type2.unit == 0) ? ADC_UNIT_1 : ADC_UNIT_2;
                uint32_t   ch   = p->type2.channel;
                uint32_t   val  = p->type2.data;

                /* Drop garbage entries the C3 DMA stream can contain */
                if (ch >= SOC_ADC_CHANNEL_NUM(unit)) {
                    invalid++;
                    continue;
                }
                if (unit == SIG_A_UNIT && ch == SIG_A_CHAN) {
                    sum_a += val; cnt_a++;
                } else if (unit == SIG_B_UNIT && ch == SIG_B_CHAN) {
                    sum_b += val; cnt_b++;
                } else {
                    invalid++;
                }
            }
        } else if (err != ESP_ERR_TIMEOUT) {
            ESP_LOGE(TAG, "adc_continuous_read: %s", esp_err_to_name(err));
        }

        int64_t now = esp_timer_get_time();
        if (now >= next_report) {
            next_report += REPORT_PERIOD_US;
            if (next_report <= now) {           /* fell behind: resync */
                next_report = now + REPORT_PERIOD_US;
            }

            int avg_a = cnt_a ? (int)(sum_a / cnt_a) : -1;
            int avg_b = cnt_b ? (int)(sum_b / cnt_b) : -1;
            int mv_a = -1, mv_b = -1;
            if (have_cali_a && cnt_a) adc_cali_raw_to_voltage(cali_a, avg_a, &mv_a);
            if (have_cali_b && cnt_b) adc_cali_raw_to_voltage(cali_b, avg_b, &mv_b);

            printf("ADC%d_CH%d: avg=%4d (%4d mV, n=%" PRIu32 ") | "
                   "ADC%d_CH%d: avg=%4d (%4d mV, n=%" PRIu32 ") | "
                   "invalid=%" PRIu32 " ovf=%" PRIu32 "\n",
                   (int)SIG_A_UNIT + 1, (int)SIG_A_CHAN, avg_a, mv_a, cnt_a,
                   (int)SIG_B_UNIT + 1, (int)SIG_B_CHAN, avg_b, mv_b, cnt_b,
                   invalid, s_overflows);

            sum_a = sum_b = 0;
            cnt_a = cnt_b = invalid = 0;
            s_overflows = 0;
        }
    }
}
```

Expected output: about 1000 samples per channel per line (`n≈1000`), since each channel runs at 10 kHz and a line covers 100 ms.
