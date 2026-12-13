# ESP32-C3 (rev v0.4): 20 kHz continuous ADC sampling, with the ADC2 erratum handled

## The erratum changes what can be built

The ESP32-C3 errata lists an ADC2 problem: ADC2 can return wrong or unstable conversion results. The errata applies it to all chip revisions, v0.4 included. ESP-IDF v5 blocks ADC2 because of it:

- **Continuous (DMA) mode:** `adc_continuous_config()` rejects any pattern entry with `unit = ADC_UNIT_2` on the C3. You can only get past this with the Kconfig override `CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3`.
- **Oneshot mode:** `adc_oneshot_new_unit()` rejects `ADC_UNIT_2` on the C3 unless `CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3` is set.
- **Wi-Fi:** even with an override, ADC2 has to share its hardware with Wi-Fi through an arbiter (a circuit that decides who gets the ADC at any moment). Reads can then fail or be delayed while Wi-Fi is running.

Turning on an override does not fix the silicon. It only lets you read samples that the errata says may be wrong. So "ADC2 channel 0 through DMA" cannot be done reliably on this chip.

## What the code below does

- **Second signal moved to ADC1.** It goes to **ADC1 channel 1 (GPIO1)** instead of ADC2 channel 0 (GPIO5). Move the wire from GPIO5 to GPIO1. The first signal stays on **ADC1 channel 0 (GPIO0)**.
- **Both channels in one DMA pattern.** The driver alternates CH0, CH1, CH0, … at **20 kHz in total**, so each channel gets **10 kHz**. That keeps the "20 kHz in total" requirement.
- **Output format.** The C3 driver delivers results in `ADC_DIGI_OUTPUT_FORMAT_TYPE2` (4 bytes per result). Each result carries its unit and channel number. The code checks both, so a stray or invalid entry never gets into an average.
- **Averaging and printing.** `app_main` keeps pulling DMA frames with `adc_continuous_read()` and adds up the samples per channel. Every 100 ms (timed with `esp_timer`) it prints the average raw value of each channel and the sample count.
- **Losing data.** If the task falls behind, the DMA pool fills up and the driver drops data. An `on_pool_ovf` callback counts this, and the code prints the count.
- **Pins.** GPIO0 and GPIO1 are also the 32 kHz crystal pins (XTAL_32K_P/N). Don't use them for ADC input on a board that fits an external 32 kHz crystal.
- **If you must stay on GPIO5.** The comment at the top of the file explains how to force ADC2 back on through Kconfig. The errata says that data is not trustworthy.

```c
/*
 * ESP32-C3 (chip rev v0.4), ESP-IDF v5.x
 *
 * Continuous (DMA) sampling at 20 kHz total, two channels interleaved
 * (10 kHz each), averages printed every 100 ms from app_main.
 *
 * ERRATUM: ESP32-C3 ADC2 can give wrong/unstable results (all revisions,
 * incl. v0.4). ESP-IDF therefore rejects ADC2 in continuous mode
 * (and oneshot mode) on the C3. The second signal is therefore taken
 * from ADC1 channel 1 (GPIO1) instead of ADC2 channel 0 (GPIO5).
 *
 *   Signal A : ADC1_CH0 -> GPIO0
 *   Signal B : ADC1_CH1 -> GPIO1   (replaces ADC2_CH0 / GPIO5)
 *
 * Not recommended: to force ADC2 anyway, enable
 * CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3 in menuconfig, set
 * SIG_B_UNIT to ADC_UNIT_2 / SIG_B_CHANNEL to ADC_CHANNEL_0 and use
 * ADC_CONV_ALTER_UNIT. Per the errata the ADC2 data is unreliable then.
 */

#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_idf_version.h"
#include "esp_adc/adc_continuous.h"
#include "soc/soc_caps.h"

static const char *TAG = "adc_cont";

/* ---- Configuration ---------------------------------------------------- */
#define SAMPLE_FREQ_HZ        20000        /* total conversion rate (both ch) */
#define PRINT_PERIOD_US       (100 * 1000) /* 100 ms */

#define SIG_A_UNIT            ADC_UNIT_1
#define SIG_A_CHANNEL         ADC_CHANNEL_0   /* GPIO0 */
#define SIG_B_UNIT            ADC_UNIT_1
#define SIG_B_CHANNEL         ADC_CHANNEL_1   /* GPIO1 (instead of ADC2_CH0) */

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 1, 0)
#define ADC_ATTEN             ADC_ATTEN_DB_12 /* ~0..2.5 V on C3 */
#else
#define ADC_ATTEN             ADC_ATTEN_DB_11
#endif
#define ADC_BITWIDTH          SOC_ADC_DIGI_MAX_BITWIDTH   /* 12 bit */

/* One result = SOC_ADC_DIGI_RESULT_BYTES (4 on C3, TYPE2 format).
 * 256 bytes = 64 results = 3.2 ms of data at 20 kHz.                     */
#define FRAME_BYTES           256
#define POOL_BYTES            (FRAME_BYTES * 8)   /* ~25 ms of buffering   */

_Static_assert(FRAME_BYTES % SOC_ADC_DIGI_RESULT_BYTES == 0,
               "frame size must be a multiple of the result size");

/* ---- Overflow counter (callback runs in ISR context) ------------------ */
static volatile uint32_t s_pool_overflows;

static bool IRAM_ATTR on_pool_ovf(adc_continuous_handle_t handle,
                                  const adc_continuous_evt_data_t *edata,
                                  void *user_data)
{
    (void)handle; (void)edata; (void)user_data;
    s_pool_overflows++;
    return false;   /* no higher-priority task woken */
}

/* ---- Driver setup ----------------------------------------------------- */
static adc_continuous_handle_t adc_init(void)
{
    adc_continuous_handle_t handle = NULL;

    adc_continuous_handle_cfg_t handle_cfg = {
        .max_store_buf_size = POOL_BYTES,
        .conv_frame_size    = FRAME_BYTES,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&handle_cfg, &handle));

    adc_digi_pattern_config_t pattern[2] = {
        {
            .atten     = ADC_ATTEN,
            .channel   = SIG_A_CHANNEL,
            .unit      = SIG_A_UNIT,
            .bit_width = ADC_BITWIDTH,
        },
        {
            .atten     = ADC_ATTEN,
            .channel   = SIG_B_CHANNEL,
            .unit      = SIG_B_UNIT,
            .bit_width = ADC_BITWIDTH,
        },
    };

    adc_continuous_config_t dig_cfg = {
        .pattern_num    = 2,
        .adc_pattern    = pattern,
        .sample_freq_hz = SAMPLE_FREQ_HZ,          /* C3 range: 611..83333 Hz */
        .conv_mode      = ADC_CONV_SINGLE_UNIT_1,  /* ADC1 only (erratum)     */
        .format         = ADC_DIGI_OUTPUT_FORMAT_TYPE2,
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));

    adc_continuous_evt_cbs_t cbs = {
        .on_conv_done = NULL,          /* we poll with a timeout instead */
        .on_pool_ovf  = on_pool_ovf,
    };
    ESP_ERROR_CHECK(adc_continuous_register_event_callbacks(handle, &cbs, NULL));

    return handle;
}

/* ---- Main ------------------------------------------------------------- */
void app_main(void)
{
    static uint8_t buf[FRAME_BYTES];   /* static: keep it off the main stack */

    adc_continuous_handle_t handle = adc_init();
    ESP_ERROR_CHECK(adc_continuous_start(handle));

    ESP_LOGI(TAG, "Sampling ADC1_CH%d (GPIO0) + ADC1_CH%d (GPIO1) at %d Hz total",
             SIG_A_CHANNEL, SIG_B_CHANNEL, SAMPLE_FREQ_HZ);

    uint64_t sum_a = 0, sum_b = 0;
    uint32_t cnt_a = 0, cnt_b = 0, invalid = 0;
    int64_t  next_print = esp_timer_get_time() + PRINT_PERIOD_US;

    while (1) {
        uint32_t got = 0;
        /* A full frame arrives every ~3.2 ms; 20 ms timeout is ample. */
        esp_err_t ret = adc_continuous_read(handle, buf, sizeof(buf), &got, 20);

        if (ret == ESP_OK) {
            for (uint32_t i = 0; i + SOC_ADC_DIGI_RESULT_BYTES <= got;
                 i += SOC_ADC_DIGI_RESULT_BYTES) {
                const adc_digi_output_data_t *p = (const adc_digi_output_data_t *)&buf[i];
                uint32_t unit = p->type2.unit;     /* 0 = ADC1, 1 = ADC2 */
                uint32_t chan = p->type2.channel;
                uint32_t data = p->type2.data;

                /* Discard anything that is not one of our ADC1 channels
                 * (invalid/garbage entries are possible). */
                if (unit != 0 || chan >= SOC_ADC_CHANNEL_NUM(0)) {
                    invalid++;
                    continue;
                }
                if (chan == SIG_A_CHANNEL) {
                    sum_a += data; cnt_a++;
                } else if (chan == SIG_B_CHANNEL) {
                    sum_b += data; cnt_b++;
                } else {
                    invalid++;
                }
            }
        } else if (ret != ESP_ERR_TIMEOUT) {
            ESP_LOGE(TAG, "adc_continuous_read failed: %s", esp_err_to_name(ret));
        }

        int64_t now = esp_timer_get_time();
        if (now >= next_print) {
            next_print += PRINT_PERIOD_US;
            if (next_print <= now) {          /* fell far behind: resync */
                next_print = now + PRINT_PERIOD_US;
            }

            uint32_t avg_a = cnt_a ? (uint32_t)(sum_a / cnt_a) : 0;
            uint32_t avg_b = cnt_b ? (uint32_t)(sum_b / cnt_b) : 0;

            printf("A(ADC1_CH%d): avg=%4" PRIu32 " n=%4" PRIu32
                   " | B(ADC1_CH%d): avg=%4" PRIu32 " n=%4" PRIu32
                   " | invalid=%" PRIu32 " ovf=%" PRIu32 "\n",
                   SIG_A_CHANNEL, avg_a, cnt_a,
                   SIG_B_CHANNEL, avg_b, cnt_b,
                   invalid, s_pool_overflows);

            sum_a = sum_b = 0;
            cnt_a = cnt_b = invalid = 0;
        }
    }
}
```

At 20 kHz total, each 100 ms window should show about 1000 samples per channel (`n≈1000`). The averages are raw 12-bit counts (0–4095). To get millivolts, create a curve-fitting calibration scheme with `adc_cali_create_scheme_curve_fitting()` and convert each average with `adc_cali_raw_to_voltage()`.
