# ESP32-C3 (rev v0.4): two-channel ADC continuous (DMA) sampling at 20 kHz total

## Silicon errata that change the design

I checked the errata database for ESP32-C3, peripheral ADC, silicon revision v0.4. Two errata apply, and neither is fixed in any revision:

1. **ADC-183, `espressif-esp32c3-adc-adc2-digital-controller-dma`** (ESP32-C3 errata v1.4, 2026-12-11): "SAR ADC2 cannot be used with the digital controller (DMA)". The ADC2 digital controller can get a false sampling-enable signal and then stop working. The vendor's workaround is "Use SAR ADC1 instead of SAR ADC2."
   - **This means the request as written (ADC2 channel 0 through `adc_continuous`) cannot be done reliably on this chip.** ESP-IDF v5 also refuses ADC2 in continuous mode on the C3. The code below follows the workaround: the second signal moves from **ADC2_CH0 (GPIO5)** to **ADC1_CH1 (GPIO1)**, so both channels are on SAR ADC1. In hardware, that means rewiring the second signal from GPIO5 to GPIO1. (Any free ADC1 channel works: GPIO0 to GPIO4 are ADC1_CH0 to CH4.)
2. **ADC-270, `espressif-esp32c3-adc-continuous-restart-sample-counter`** (same document): if DMA continuous mode is stopped and then started again, the internal sample counter is not cleared, and you can get garbled data or fewer samples than configured.
   - The code avoids this by starting the conversion **once** and never calling `adc_continuous_stop()` / `adc_continuous_start()` again. If the pool overflows, it just keeps reading; it does not restart. If your application ever has to restart the conversion, apply the vendor workaround before each start: set and then clear `SYSTEM_APB_SARADC_RST`, write `APB_SARADC_APB_ADC_EOF_NUM` with every value from the previous one down to 0, and only then start. This can take up to about 14 ms. Also check whether your ESP-IDF version already does this inside the driver.

## How the code works

- The total rate is 20 kHz (`sample_freq_hz = 20000`). The pattern alternates ADC1_CH0 and ADC1_CH1, so each channel gets about 10 kHz.
- The ESP32-C3 needs `ADC_CONV_SINGLE_UNIT_1` and `ADC_DIGI_OUTPUT_FORMAT_TYPE2`. Each result is `SOC_ADC_DIGI_RESULT_BYTES` (4 bytes on the C3).
- One DMA frame is 256 conversions (1024 bytes), which is about 12.8 ms at 20 kHz. `app_main` reads frames in a loop, keeps a sum and a count per channel, and every 100 ms (timed with `esp_timer_get_time()`) prints each channel's average raw value and the number of samples behind it.
- Every result is checked for a valid unit and channel before it is counted, so a corrupted entry is dropped instead of skewing an average.

```c
/*
 * ESP32-C3 (chip revision v0.4), ESP-IDF v5.x
 * Continuous (DMA) ADC sampling of two channels at 20 kHz total,
 * printing the average of each channel every 100 ms from app_main.
 *
 * Errata taken into account (ESP32-C3 Series SoC Errata v1.4, 2026-12-11):
 *  - ADC-183  espressif-esp32c3-adc-adc2-digital-controller-dma
 *      SAR ADC2 cannot be used with the digital controller (DMA).
 *      -> The requested ADC2_CH0 (GPIO5) is replaced by ADC1_CH1 (GPIO1).
 *  - ADC-270  espressif-esp32c3-adc-continuous-restart-sample-counter
 *      Stop/restart of DMA continuous mode leaves the sample counter
 *      uncleared -> garbled or missing samples.
 *      -> The conversion is started exactly once and never stopped/restarted.
 */

#include <stdio.h>
#include <stdint.h>
#include <string.h>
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

#define ADC_TOTAL_SAMPLE_FREQ_HZ   20000      /* total rate over all channels  */
#define PRINT_PERIOD_US            100000     /* 100 ms                        */

#define CONV_PER_FRAME             256        /* conversions per DMA frame     */
#define ADC_FRAME_BYTES            (CONV_PER_FRAME * SOC_ADC_DIGI_RESULT_BYTES)
#define ADC_POOL_BYTES             (ADC_FRAME_BYTES * 4)

/* Channel A: ADC1_CH0 = GPIO0 (as requested). */
#define CH_A_CHANNEL               ADC_CHANNEL_0
/*
 * Channel B: requested as ADC2_CH0 (GPIO5).
 * Workaround for espressif-esp32c3-adc-adc2-digital-controller-dma
 * (esp-chip-errata-esp32c3 rev v1.4, ADC-183): SAR ADC2 must not be driven
 * by the digital controller (DMA). Use SAR ADC1 instead -> ADC1_CH1 = GPIO1.
 * Wire the second signal to GPIO1 instead of GPIO5.
 */
#define CH_B_CHANNEL               ADC_CHANNEL_1

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 2, 0)
#define ADC_ATTEN                  ADC_ATTEN_DB_12   /* ~0..2.5 V+ full scale */
#else
#define ADC_ATTEN                  ADC_ATTEN_DB_11
#endif

/* ---- Driver setup ----------------------------------------------------- */

static adc_continuous_handle_t adc_init(void)
{
    adc_continuous_handle_t handle = NULL;

    adc_continuous_handle_cfg_t handle_cfg = {
        .max_store_buf_size = ADC_POOL_BYTES,
        .conv_frame_size    = ADC_FRAME_BYTES,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&handle_cfg, &handle));

    /* Both pattern entries are on SAR ADC1 (see ADC-183 above). */
    adc_digi_pattern_config_t pattern[2] = {
        {
            .atten     = ADC_ATTEN,
            .channel   = CH_A_CHANNEL,
            .unit      = ADC_UNIT_1,
            .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,
        },
        {
            .atten     = ADC_ATTEN,
            .channel   = CH_B_CHANNEL,
            .unit      = ADC_UNIT_1,
            .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,
        },
    };

    adc_continuous_config_t dig_cfg = {
        .pattern_num    = 2,
        .adc_pattern    = pattern,
        .sample_freq_hz = ADC_TOTAL_SAMPLE_FREQ_HZ,  /* 20 kHz total, ~10 kHz each */
        .conv_mode      = ADC_CONV_SINGLE_UNIT_1,    /* ADC1 only (ADC-183)       */
        .format         = ADC_DIGI_OUTPUT_FORMAT_TYPE2, /* required on ESP32-C3  */
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));

    return handle;
}

/* ---- Main ------------------------------------------------------------- */

void app_main(void)
{
    static uint8_t buf[ADC_FRAME_BYTES];

    adc_continuous_handle_t handle = adc_init();

    /*
     * Workaround for espressif-esp32c3-adc-continuous-restart-sample-counter
     * (esp-chip-errata-esp32c3 rev v1.4, ADC-270): stopping and restarting
     * DMA continuous mode does not clear the internal sample counter.
     * The conversion is therefore started once here and never stopped or
     * restarted. If a restart is ever needed, first set/clear
     * SYSTEM_APB_SARADC_RST and write APB_SARADC_APB_ADC_EOF_NUM from its
     * previous value down to 0 (can take up to ~14 ms), then start.
     */
    ESP_ERROR_CHECK(adc_continuous_start(handle));

    ESP_LOGI(TAG, "Sampling ADC1_CH%d (GPIO0) and ADC1_CH%d (GPIO1) at %d Hz total",
             CH_A_CHANNEL, CH_B_CHANNEL, ADC_TOTAL_SAMPLE_FREQ_HZ);

    uint64_t sum_a = 0, sum_b = 0;
    uint32_t cnt_a = 0, cnt_b = 0;
    uint32_t dropped = 0;
    int64_t next_print = esp_timer_get_time() + PRINT_PERIOD_US;

    while (1) {
        uint32_t len = 0;
        /* Timeout of 50 ms: one frame normally arrives every ~12.8 ms. */
        esp_err_t ret = adc_continuous_read(handle, buf, sizeof(buf), &len, 50);

        if (ret == ESP_OK) {
            for (uint32_t i = 0; i + SOC_ADC_DIGI_RESULT_BYTES <= len;
                 i += SOC_ADC_DIGI_RESULT_BYTES) {
                const adc_digi_output_data_t *p = (const adc_digi_output_data_t *)&buf[i];
                uint32_t unit = p->type2.unit;
                uint32_t chan = p->type2.channel;
                uint32_t data = p->type2.data;

                /* Only ADC1 results are expected; drop anything invalid. */
                if (unit != 0 || chan >= SOC_ADC_CHANNEL_NUM(ADC_UNIT_1)) {
                    dropped++;
                    continue;
                }
                if (chan == CH_A_CHANNEL) {
                    sum_a += data;
                    cnt_a++;
                } else if (chan == CH_B_CHANNEL) {
                    sum_b += data;
                    cnt_b++;
                } else {
                    dropped++;
                }
            }
        } else if (ret != ESP_ERR_TIMEOUT) {
            /* Do NOT stop/restart the driver here (ADC-270). Just report. */
            ESP_LOGW(TAG, "adc_continuous_read: %s", esp_err_to_name(ret));
        }

        int64_t now = esp_timer_get_time();
        if (now >= next_print) {
            if (cnt_a && cnt_b) {
                printf("ADC1_CH%d avg: %4lu (n=%lu) | ADC1_CH%d avg: %4lu (n=%lu)",
                       CH_A_CHANNEL, (unsigned long)(sum_a / cnt_a), (unsigned long)cnt_a,
                       CH_B_CHANNEL, (unsigned long)(sum_b / cnt_b), (unsigned long)cnt_b);
            } else {
                printf("No samples for one or both channels (n_a=%lu, n_b=%lu)",
                       (unsigned long)cnt_a, (unsigned long)cnt_b);
            }
            if (dropped) {
                printf(" | dropped=%lu", (unsigned long)dropped);
            }
            printf("\n");

            sum_a = sum_b = 0;
            cnt_a = cnt_b = dropped = 0;
            /* Keep a steady 100 ms grid even if a print came late. */
            do {
                next_print += PRINT_PERIOD_US;
            } while (next_print <= now);
        }
    }
}
```
