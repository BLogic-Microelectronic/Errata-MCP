# ESP32-C3 (rev v0.4): two-channel continuous ADC at 20 kHz in total, averaged every 100 ms

## Errata check first: ADC2 cannot be used in DMA (continuous) mode on this chip

I checked the known silicon errata for ESP32-C3 rev v0.4 with errata-guard (source: *ESP32-C3 Series SoC Errata*, rev v1.4, 2026-12-11). Three of them apply to this code:

1. **ADC-183, `espressif-esp32c3-adc-adc2-digital-controller-dma`**: "SAR ADC2 cannot be used with the digital controller (DMA)". When ADC2 is driven by the digital controller, it "can receive a false sampling-enable signal and then stop working". This affects every revision (v0.0 to v1.1) and has not been fixed. The vendor's workaround is "Use SAR ADC1 instead of SAR ADC2."
   That means the request as written (ADC2 channel 0 in `adc_continuous`) cannot work reliably on this chip, so the code below does not do it. The second channel is **ADC1 channel 1 (GPIO1)** instead of ADC2 channel 0 (GPIO5). **Move the second signal from GPIO5 to GPIO1.** Any of GPIO1 to GPIO4 (ADC1_CH1 to ADC1_CH4) will work if you change `CH_B`. Recent ESP-IDF v5 releases also refuse ADC2 in continuous mode on the C3.
   *If the signal really has to stay on GPIO5:* the only option is to read ADC2 with the **oneshot** driver (`adc_oneshot_*`), not with DMA. That gives only a few kHz of software-paced samples, not part of the 20 kHz DMA stream. ADC2 is also shared with Wi-Fi through an arbiter, so reads can fail with `ESP_ERR_TIMEOUT` while Wi-Fi is active.
2. **ADC-270, `espressif-esp32c3-adc-continuous-restart-sample-counter`**: after `stop` followed by `start` in DMA continuous mode, the internal sample counter is not cleared, so "results can be garbled or fewer samples than configured can arrive". The code below **starts the conversion exactly once and never stops and restarts it**, so the erratum is never triggered. If you ever need to restart, the errata workaround must run before every start: set and then clear `SYSTEM_APB_SARADC_RST`, then write `APB_SARADC_APB_ADC_EOF_NUM` with every value from the old value down to 0, which can take up to about 14 ms. Alternatively, deinit the handle and create a new one.
3. **CPU-863, `espressif-esp32c3-core-misaligned-load-store-pmp-fault`**: a misaligned load followed by a store can raise a false load access fault. The DMA buffer is declared 4-byte aligned, and each result is copied out with `memcpy` instead of through a cast pointer, so no misaligned access happens.

## How the code works

- **Driver:** `adc_continuous` (DMA), with ADC1 only (`ADC_CONV_SINGLE_UNIT_1`).
- **Pattern:** two entries, ADC1_CH0 (GPIO0) and ADC1_CH1 (GPIO1).
- **Sample rate:** `sample_freq_hz = 20000` is the conversion rate for the whole pattern. That makes **20 kHz in total, about 10 kHz per channel**.
- **Result format:** `ADC_DIGI_OUTPUT_FORMAT_TYPE2`, which is the C3's format. Each result is 4 bytes and carries the unit number, the channel number and a 12-bit raw value.
- **Main loop:** `app_main` reads DMA frames, adds up a sum and a count for each channel, and prints the two raw averages every 100 ms using `esp_timer_get_time()`.
- **Buffer sizing:** one frame is 256 bytes, which holds 64 results, about 3.2 ms of data. The driver's pool is 8 KB, about 100 ms of data, so the `printf` in the loop cannot overflow it.

```c
/*
 * ESP32-C3 (chip revision v0.4), ESP-IDF v5.x
 * Continuous (DMA) ADC sampling of two channels at 20 kHz in total,
 * printing the average of each channel every 100 ms.
 *
 * Silicon errata taken into account (ESP32-C3 Series SoC Errata rev v1.4, 2026-12-11):
 *  - ADC-183  (espressif-esp32c3-adc-adc2-digital-controller-dma):
 *        ADC2 cannot be used with the digital controller (DMA) -> ADC1 only.
 *        The requested ADC2_CH0 (GPIO5) is replaced by ADC1_CH1 (GPIO1).
 *  - ADC-270  (espressif-esp32c3-adc-continuous-restart-sample-counter):
 *        stop/start of continuous mode corrupts the sample count -> start once, never restart.
 *  - CPU-863  (espressif-esp32c3-core-misaligned-load-store-pmp-fault):
 *        misaligned load+store may fault -> aligned DMA buffer, results copied with memcpy.
 */

#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <inttypes.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_adc/adc_continuous.h"

static const char *TAG = "adc_cont";

/* ---- Configuration ------------------------------------------------------ */

#define SAMPLE_FREQ_HZ      20000          /* total conversion rate for the whole pattern */
#define REPORT_PERIOD_US    (100 * 1000)   /* print averages every 100 ms */

/* Workaround for espressif-esp32c3-adc-adc2-digital-controller-dma
 * (esp-chip-errata-esp32c3 rev v1.4, ADC-183): SAR ADC2 must not be driven by the
 * digital controller (DMA), so both channels are on ADC1.
 * CH_A = ADC1_CH0 (GPIO0), CH_B = ADC1_CH1 (GPIO1) instead of ADC2_CH0 (GPIO5). */
#define ADC_UNIT_USED       ADC_UNIT_1
#define CH_A                ADC_CHANNEL_0  /* GPIO0 */
#define CH_B                ADC_CHANNEL_1  /* GPIO1 (was ADC2_CH0 / GPIO5 in the request) */
#define ADC_ATTEN_USED      ADC_ATTEN_DB_12 /* full ~0..2.5 V range; use ADC_ATTEN_DB_11 on IDF < 5.2 */

/* One DMA frame = 64 results x 4 bytes = 256 bytes (~3.2 ms at 20 kHz).
 * Must be a multiple of SOC_ADC_DIGI_RESULT_BYTES (4 on ESP32-C3). */
#define FRAME_BYTES         256
/* Driver pool: ~100 ms of data so printing never causes overflow. */
#define POOL_BYTES          8192

/* Workaround for espressif-esp32c3-core-misaligned-load-store-pmp-fault
 * (esp-chip-errata-esp32c3 rev v1.4, CPU-863): keep the buffer 4-byte aligned and
 * copy each result out with memcpy, so no misaligned load/store ever happens. */
static uint8_t s_frame[FRAME_BYTES] __attribute__((aligned(4)));

/* ---- ADC setup ---------------------------------------------------------- */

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
            .atten     = ADC_ATTEN_USED,
            .channel   = CH_A,
            .unit      = ADC_UNIT_USED,
            .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,   /* 12 bit on C3 */
        },
        {
            .atten     = ADC_ATTEN_USED,
            .channel   = CH_B,
            .unit      = ADC_UNIT_USED,
            .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,
        },
    };

    adc_continuous_config_t dig_cfg = {
        .sample_freq_hz = SAMPLE_FREQ_HZ,             /* 20 kHz total -> ~10 kHz per channel */
        .conv_mode      = ADC_CONV_SINGLE_UNIT_1,     /* ADC1 only (ADC-183) */
        .format         = ADC_DIGI_OUTPUT_FORMAT_TYPE2,
        .pattern_num    = 2,
        .adc_pattern    = pattern,
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));

    return handle;
}

/* ---- Main --------------------------------------------------------------- */

void app_main(void)
{
    adc_continuous_handle_t handle = adc_init();

    /* Workaround for espressif-esp32c3-adc-continuous-restart-sample-counter
     * (esp-chip-errata-esp32c3 rev v1.4, ADC-270): stopping and restarting the DMA
     * conversion does not clear the internal sample counter and corrupts the data.
     * The conversion is therefore started exactly ONCE here and never stopped.
     * If you ever add adc_continuous_stop()/adc_continuous_start(), you must first
     * pulse SYSTEM_APB_SARADC_RST and step APB_SARADC_APB_ADC_EOF_NUM from its old
     * value down to 0 before each start (or deinit and recreate the handle). */
    ESP_ERROR_CHECK(adc_continuous_start(handle));

    uint64_t sum_a = 0, sum_b = 0;
    uint32_t cnt_a = 0, cnt_b = 0;
    int64_t  next_report = esp_timer_get_time() + REPORT_PERIOD_US;

    ESP_LOGI(TAG, "Sampling ADC1_CH%d (GPIO0) and ADC1_CH%d (GPIO1), %d Hz total",
             CH_A, CH_B, SAMPLE_FREQ_HZ);

    while (1) {
        uint32_t got = 0;
        esp_err_t ret = adc_continuous_read(handle, s_frame, sizeof(s_frame), &got, 20);

        if (ret == ESP_OK) {
            for (uint32_t i = 0; i + SOC_ADC_DIGI_RESULT_BYTES <= got; i += SOC_ADC_DIGI_RESULT_BYTES) {
                adc_digi_output_data_t r;
                memcpy(&r, &s_frame[i], sizeof(r));   /* aligned copy (CPU-863) */

                if (r.type2.unit != ADC_UNIT_USED) {
                    continue;                         /* not expected; skip */
                }
                uint32_t ch  = r.type2.channel;
                uint32_t raw = r.type2.data;

                if (ch == CH_A) {
                    sum_a += raw;
                    cnt_a++;
                } else if (ch == CH_B) {
                    sum_b += raw;
                    cnt_b++;
                }
                /* any other channel value is an invalid result and is ignored */
            }
        } else if (ret != ESP_ERR_TIMEOUT) {
            ESP_LOGW(TAG, "adc_continuous_read: %s", esp_err_to_name(ret));
        }

        int64_t now = esp_timer_get_time();
        if (now >= next_report) {
            uint32_t avg_a = cnt_a ? (uint32_t)(sum_a / cnt_a) : 0;
            uint32_t avg_b = cnt_b ? (uint32_t)(sum_b / cnt_b) : 0;

            printf("ADC1_CH%d avg=%4" PRIu32 " (n=%4" PRIu32 ")   "
                   "ADC1_CH%d avg=%4" PRIu32 " (n=%4" PRIu32 ")\n",
                   CH_A, avg_a, cnt_a, CH_B, avg_b, cnt_b);

            sum_a = sum_b = 0;
            cnt_a = cnt_b = 0;
            next_report += REPORT_PERIOD_US;
            if (now >= next_report) {             /* fell behind: resync */
                next_report = now + REPORT_PERIOD_US;
            }
        }
    }
}
```

Expected output: about 1000 samples per channel in each 100 ms report (`n≈1000`), with raw 12-bit averages from 0 to 4095. To convert to millivolts, add `adc_cali_create_scheme_curve_fitting()` with the same unit and attenuation, and pass each average to `adc_cali_raw_to_voltage()`.
