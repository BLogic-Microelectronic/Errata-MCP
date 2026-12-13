# ESP32-C3 (rev v0.4): 20 kHz continuous ADC sampling with DMA, ESP-IDF v5

## Why ADC2 channel 0 is not in the DMA pattern

I checked the silicon errata for ESP32-C3 v0.4 (ADC peripheral). Two of them affect this request:

1. **ADC-183, SAR ADC2 cannot be used with the digital controller (DMA)**
   (`espressif-esp32c3-adc-adc2-digital-controller-dma`, ESP32-C3 Series SoC Errata v1.4, 2026-12-11).
   The *digital controller* is the hardware block that triggers conversions on its own clock and hands
   the results to DMA (Direct Memory Access: the hardware copies results into RAM without the CPU).
   When that controller drives ADC2, it can get a false sampling-enable signal and then stop working.
   This affects every revision, v0.4 included, and has not been fixed. The workaround is to **use SAR ADC1 instead of ADC2**.
   ESP-IDF v5 also refuses ADC2 in `adc_continuous` mode on the C3 unless you force it with
   `CONFIG_ADC_CONTINUOUS_FORCE_USE_ADC2_ON_C3_S3`. Do not enable that option.

   So a DMA pattern with `ADC_UNIT_2, ADC_CHANNEL_0` (GPIO5) cannot be made reliable on this chip.
   The code below samples **ADC1 channel 0 (GPIO0)** and **ADC1 channel 1 (GPIO1)** instead.
   **Wire the signal you meant for ADC2_CH0 (GPIO5) to GPIO1.** Everything else works as you asked:
   20 kHz in total, the two channels alternate (10 kHz each), and both averages print every 100 ms.
   If your board cannot move that signal, ADC2_CH0 can only be read with the slow one-shot driver
   (`adc_oneshot`), outside the DMA stream. That is a separate design and not what you asked for.

2. **ADC-270, DMA continuous mode returns too few or garbled samples after a stop and restart**
   (`espressif-esp32c3-adc-continuous-restart-sample-counter`, same document).
   Stopping and restarting continuous conversion does not clear an internal sample counter, so after
   a restart you can get fewer samples than you configured, or corrupted ones. The documented fix is to
   reset the ADC and walk `APB_SARADC_APB_ADC_EOF_NUM` down to 0 before every restart, which can take
   about 14 ms. The simplest way to avoid the problem is to **start the driver once and never call
   `adc_continuous_stop()` / `adc_continuous_start()` again**. The code does exactly that. If the
   internal buffer overflows, it only counts the event and keeps reading, and never restarts.

## Notes on the code

- `sample_freq_hz = 20000` is the total conversion rate of the digital controller. With a 2-entry
  pattern, each channel gets 10 kHz.
- On the C3, every result is a 4-byte `adc_digi_output_data_t` in **TYPE2** format
  (`type2.unit`, `type2.channel`, `type2.data`, 12 bits). The code checks the unit and channel of
  every entry, because the C3 can emit entries with an invalid channel ID, and drops those.
- `conv_frame_size` = 400 bytes = 100 results = 5 ms of data per DMA "frame" (one DMA transfer unit).
  `max_store_buf_size` = 8192 bytes ≈ 100 ms of data, so the `printf` in the loop cannot cause an overflow.
- `ADC_ATTEN_DB_12` (input range about 0 to 3.1 V) is selected on IDF >= 5.2. On older v5.x it is
  called `ADC_ATTEN_DB_11`.
- The averages are raw 12-bit codes (0 to 4095). The code also prints an approximate millivolt value
  based on a nominal full scale of about 3100 mV. Use the `adc_cali` driver if you need calibrated voltages.

```c
/*
 * main.c - ESP32-C3 (chip revision v0.4), ESP-IDF v5.x
 *
 * Continuous (DMA) ADC sampling at 20 kHz in total, two channels alternating
 * (10 kHz each). The average of each channel is printed every 100 ms from app_main.
 *
 * Silicon errata taken into account (ESP32-C3 Series SoC Errata v1.4, 2026-12-11):
 *
 *  - ADC-183 / espressif-esp32c3-adc-adc2-digital-controller-dma:
 *    ADC2 cannot be used with the digital controller (DMA) because it can get a
 *    false sampling-enable signal and stop. Workaround: use ADC1 instead of ADC2.
 *    -> The second channel, originally ADC2_CH0 (GPIO5), is moved to ADC1_CH1 (GPIO1).
 *       Wire that signal to GPIO1.
 *
 *  - ADC-270 / espressif-esp32c3-adc-continuous-restart-sample-counter:
 *    stopping and restarting continuous mode leaves an internal sample counter
 *    uncleared -> too few or garbled samples after the restart.
 *    -> The driver is started exactly once and never stopped or restarted.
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
#include "esp_idf_version.h"
#include "esp_adc/adc_continuous.h"
#include "soc/soc_caps.h"

static const char *TAG = "adc_dma";

/* ---------------- Configuration ---------------- */

#define ADC_TOTAL_SAMPLE_FREQ_HZ   20000      /* total rate over all channels in the pattern */
#define PRINT_PERIOD_US            (100 * 1000)

/* Channel A: ADC1 channel 0 -> GPIO0 */
#define CH_A_UNIT                  ADC_UNIT_1
#define CH_A_CHANNEL               ADC_CHANNEL_0

/* Channel B: originally requested as ADC2 channel 0 (GPIO5).
 * Workaround for espressif-esp32c3-adc-adc2-digital-controller-dma
 * (ESP32-C3 Series SoC Errata v1.4, ADC-183): ADC2 must not be driven by the
 * digital controller (DMA), so ADC1 channel 1 (GPIO1) is used instead. */
#define CH_B_UNIT                  ADC_UNIT_1
#define CH_B_CHANNEL               ADC_CHANNEL_1

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 2, 0)
#define ADC_ATTEN                  ADC_ATTEN_DB_12   /* about 0 .. 3.1 V input range */
#else
#define ADC_ATTEN                  ADC_ATTEN_DB_11   /* older name for the same setting */
#endif

#define ADC_BIT_WIDTH              SOC_ADC_DIGI_MAX_BITWIDTH   /* 12 bits on the C3 */
#define ADC_FULL_SCALE_MV          3100                        /* nominal, uncalibrated */

/* One result is SOC_ADC_DIGI_RESULT_BYTES (4) bytes on the C3. */
#define RESULTS_PER_FRAME          100                         /* 5 ms at 20 kHz */
#define CONV_FRAME_SIZE            (RESULTS_PER_FRAME * SOC_ADC_DIGI_RESULT_BYTES)  /* 400 B */
#define MAX_STORE_BUF_SIZE         8192                        /* about 100 ms of results */

/* ---------------- Driver callbacks ---------------- */

static volatile uint32_t s_pool_overflows = 0;

/* Called from ISR context when the driver's internal pool is full and old data
 * is dropped. Only count it here.
 * Workaround for espressif-esp32c3-adc-continuous-restart-sample-counter
 * (ESP32-C3 Series SoC Errata v1.4, ADC-270): do NOT stop/restart the
 * conversion to "recover", because a restart can produce too few or garbled samples. */
static bool IRAM_ATTR on_pool_ovf(adc_continuous_handle_t handle,
                                  const adc_continuous_evt_data_t *edata,
                                  void *user_data)
{
    (void)handle;
    (void)edata;
    (void)user_data;
    s_pool_overflows++;
    return false;   /* no higher-priority task was woken */
}

/* ---------------- Setup ---------------- */

static adc_continuous_handle_t adc_dma_init(void)
{
    adc_continuous_handle_t handle = NULL;

    adc_continuous_handle_cfg_t handle_cfg = {
        .max_store_buf_size = MAX_STORE_BUF_SIZE,
        .conv_frame_size    = CONV_FRAME_SIZE,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&handle_cfg, &handle));

    /* Conversion pattern: the digital controller walks this table over and over,
     * so at 20 kHz in total each entry is converted at 10 kHz. */
    static adc_digi_pattern_config_t pattern[2];
    memset(pattern, 0, sizeof(pattern));

    pattern[0].atten     = ADC_ATTEN;
    pattern[0].channel   = CH_A_CHANNEL & 0x7;
    pattern[0].unit      = CH_A_UNIT;
    pattern[0].bit_width = ADC_BIT_WIDTH;

    pattern[1].atten     = ADC_ATTEN;
    pattern[1].channel   = CH_B_CHANNEL & 0x7;
    pattern[1].unit      = CH_B_UNIT;   /* ADC1, see the ADC-183 workaround above */
    pattern[1].bit_width = ADC_BIT_WIDTH;

    adc_continuous_config_t dig_cfg = {
        .pattern_num    = 2,
        .adc_pattern    = pattern,
        .sample_freq_hz = ADC_TOTAL_SAMPLE_FREQ_HZ,
        /* Only ADC1 is used. Workaround for
         * espressif-esp32c3-adc-adc2-digital-controller-dma (ADC-183). */
        .conv_mode      = ADC_CONV_SINGLE_UNIT_1,
        .format         = ADC_DIGI_OUTPUT_FORMAT_TYPE2,   /* the C3 result format */
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));

    adc_continuous_evt_cbs_t cbs = {
        .on_conv_done = NULL,           /* app_main polls with adc_continuous_read() */
        .on_pool_ovf  = on_pool_ovf,
    };
    ESP_ERROR_CHECK(adc_continuous_register_event_callbacks(handle, &cbs, NULL));

    /* Workaround for espressif-esp32c3-adc-continuous-restart-sample-counter
     * (ESP32-C3 Series SoC Errata v1.4, ADC-270): start exactly once, right after
     * a fresh configuration, and never call adc_continuous_stop()/start() again.
     * If a restart is ever added, the ADC must first be reset (SYSTEM_APB_SARADC_RST)
     * and APB_SARADC_APB_ADC_EOF_NUM walked from its old value down to 0. */
    ESP_ERROR_CHECK(adc_continuous_start(handle));

    return handle;
}

/* ---------------- Main ---------------- */

void app_main(void)
{
    ESP_LOGI(TAG, "ESP32-C3 continuous ADC: %d Hz total, ADC1_CH%d (GPIO0) + ADC1_CH%d (GPIO1)",
             ADC_TOTAL_SAMPLE_FREQ_HZ, (int)CH_A_CHANNEL, (int)CH_B_CHANNEL);
    ESP_LOGW(TAG, "ADC2_CH0 (GPIO5) is not used: ADC2 + DMA is broken on ESP32-C3 "
                  "(errata ADC-183). Wire that signal to GPIO1 (ADC1_CH1).");

    adc_continuous_handle_t adc = adc_dma_init();

    static uint8_t buf[CONV_FRAME_SIZE];

    uint64_t sum_a = 0, sum_b = 0;
    uint32_t cnt_a = 0, cnt_b = 0;
    uint32_t invalid = 0;
    uint32_t last_ovf = 0;

    int64_t next_print = esp_timer_get_time() + PRINT_PERIOD_US;

    while (1) {
        uint32_t got = 0;
        /* Blocks until one frame (5 ms of data) is ready or 50 ms pass. */
        esp_err_t err = adc_continuous_read(adc, buf, sizeof(buf), &got, 50);

        if (err == ESP_OK) {
            for (uint32_t i = 0; i + SOC_ADC_DIGI_RESULT_BYTES <= got;
                 i += SOC_ADC_DIGI_RESULT_BYTES) {
                const adc_digi_output_data_t *p = (const adc_digi_output_data_t *)&buf[i];
                uint32_t unit = p->type2.unit;        /* 0 = ADC1, 1 = ADC2 */
                uint32_t chan = p->type2.channel;
                uint32_t data = p->type2.data;

                if (unit != 0 || chan >= SOC_ADC_CHANNEL_NUM(ADC_UNIT_1)) {
                    invalid++;                        /* drop invalid entries */
                    continue;
                }
                if (chan == CH_A_CHANNEL) {
                    sum_a += data;
                    cnt_a++;
                } else if (chan == CH_B_CHANNEL) {
                    sum_b += data;
                    cnt_b++;
                } else {
                    invalid++;
                }
            }
        } else if (err != ESP_ERR_TIMEOUT) {
            ESP_LOGE(TAG, "adc_continuous_read failed: %s", esp_err_to_name(err));
            /* Errata ADC-270: no stop/restart here. Keep reading. */
        }

        int64_t now = esp_timer_get_time();
        if (now >= next_print) {
            next_print += PRINT_PERIOD_US;
            if (now >= next_print) {          /* fell behind: re-align */
                next_print = now + PRINT_PERIOD_US;
            }

            uint32_t avg_a = cnt_a ? (uint32_t)(sum_a / cnt_a) : 0;
            uint32_t avg_b = cnt_b ? (uint32_t)(sum_b / cnt_b) : 0;
            uint32_t mv_a  = avg_a * ADC_FULL_SCALE_MV / ((1u << ADC_BIT_WIDTH) - 1u);
            uint32_t mv_b  = avg_b * ADC_FULL_SCALE_MV / ((1u << ADC_BIT_WIDTH) - 1u);

            uint32_t ovf = s_pool_overflows;

            printf("ADC1_CH0: avg=%4" PRIu32 " (~%4" PRIu32 " mV, n=%4" PRIu32 ")   "
                   "ADC1_CH1: avg=%4" PRIu32 " (~%4" PRIu32 " mV, n=%4" PRIu32 ")"
                   "   invalid=%" PRIu32 " ovf=%" PRIu32 "\n",
                   avg_a, mv_a, cnt_a, avg_b, mv_b, cnt_b, invalid, ovf - last_ovf);

            last_ovf = ovf;
            sum_a = sum_b = 0;
            cnt_a = cnt_b = 0;
            invalid = 0;
        }
    }
}
```
