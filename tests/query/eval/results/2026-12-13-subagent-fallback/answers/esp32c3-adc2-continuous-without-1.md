# ESP32-C3 (v0.4): two-channel ADC continuous sampling at 20 kHz

## The errata problem with ADC2 on the ESP32-C3

The request asks for ADC1 channel 0 (GPIO0) plus ADC2 channel 0 (GPIO5) in DMA (continuous) mode. On the ESP32-C3 that combination cannot be made to work reliably, and this holds for every chip revision, v0.4 included:

- **ESP32-C3 errata, ADC2 (hardware limitation):** ADC2 conversion results can be wrong. Espressif's workaround is "use ADC1 instead". ESP-IDF v5 follows the errata. On the C3, `SOC_ADC_DIG_SUPPORTED_UNIT(unit)` is true **only for ADC1**, so the `adc_continuous` driver rejects any pattern with `unit = ADC_UNIT_2` (`adc_continuous_config()` returns `ESP_ERR_INVALID_ARG`). `ADC_CONV_BOTH_UNIT` and `ADC_CONV_ALTER_UNIT` are not usable on the C3 either.
- ADC2 one-shot mode is also disabled by default on the C3 for the same reason. It can only be forced on with `CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3`, and Espressif warns that the results may then be invalid. It would also not be DMA, and it would have to share the ADC with the DMA stream. It is not a real solution.

**The errata-compliant fix:** move the second signal from GPIO5 (ADC2_CH0) to a free ADC1 pin. The code below uses **GPIO1 = ADC1_CH1**. It then samples **ADC1_CH0 + ADC1_CH1** with one continuous-mode pattern. The 20 kHz total rate is split across the two channels, so each channel gets about 10 kHz. 20 kHz lies within the C3's digital-controller range of roughly 611 Hz to 83.3 kHz.

Other points handled in the code:
- The C3 uses output format **TYPE2**. Each 4-byte result carries its own `unit` and `channel` fields. The code checks those fields instead of assuming that results arrive in pattern order, and it drops entries with an invalid unit or channel.
- The frame size is a multiple of `SOC_ADC_DIGI_DATA_BYTES_PER_CONV` (4 bytes on the C3).
- The code uses `ADC_ATTEN_DB_12` (the name in IDF 5.2 and later), with a fallback to `ADC_ATTEN_DB_11` on older 5.x versions.
- If the ring buffer overflows (`on_pool_ovf`), the overflow is counted and reported rather than silently losing data.
- `app_main` drains the DMA results and prints both averages every 100 ms (raw counts, plus mV when curve-fitting calibration is available).

If you really cannot move the signal off GPIO5, there is no supported way on the ESP32-C3 to sample it with DMA. Use a different ADC1 pin (GPIO0 to GPIO4) or an external ADC.

```c
/*
 * ESP32-C3 (rev v0.4), ESP-IDF v5.x
 * Continuous (DMA) ADC sampling, 20 kHz total, two channels, averages every 100 ms.
 *
 * ERRATA NOTE: ADC2 on ESP32-C3 is not usable in continuous/DMA mode (hardware
 * limitation; ADC2 results may be wrong). ESP-IDF therefore only allows ADC1 in
 * adc_continuous on this chip. The second signal is moved from GPIO5 (ADC2_CH0)
 * to GPIO1 (ADC1_CH1). Wire your second input to GPIO1.
 *
 *   Signal A : GPIO0 -> ADC1_CH0
 *   Signal B : GPIO1 -> ADC1_CH1   (instead of GPIO5 / ADC2_CH0)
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
#include "soc/soc_caps.h"
#include "esp_adc/adc_continuous.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"

static const char *TAG = "adc_dma";

/* ---------------- configuration ---------------- */
#define ADC_TOTAL_SAMPLE_FREQ_HZ   20000              /* total, shared by both channels */
#define PRINT_PERIOD_US            (100 * 1000)       /* 100 ms */

#define SIG_A_CHANNEL              ADC_CHANNEL_0      /* GPIO0 */
#define SIG_B_CHANNEL              ADC_CHANNEL_1      /* GPIO1 (replaces ADC2_CH0/GPIO5, see errata) */
#define NUM_CHANNELS               2

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 2, 0)
#define ADC_ATTEN                  ADC_ATTEN_DB_12
#else
#define ADC_ATTEN                  ADC_ATTEN_DB_11
#endif
#define ADC_BITWIDTH               SOC_ADC_DIGI_MAX_BITWIDTH   /* 12 bit on C3 */

/* Frame: 256 results * 4 bytes = 1024 bytes  ~ 12.8 ms of data at 20 kHz */
#define BYTES_PER_RESULT           SOC_ADC_DIGI_DATA_BYTES_PER_CONV   /* 4 on C3 */
#define CONV_FRAME_SIZE            (256 * BYTES_PER_RESULT)
#define MAX_STORE_BUF_SIZE         (CONV_FRAME_SIZE * 4)

_Static_assert(CONV_FRAME_SIZE % SOC_ADC_DIGI_DATA_BYTES_PER_CONV == 0,
               "conv frame size must be a multiple of the per-result size");

/* ---------------- state ---------------- */
static const adc_channel_t s_channels[NUM_CHANNELS] = { SIG_A_CHANNEL, SIG_B_CHANNEL };
static volatile uint32_t   s_overflow_count = 0;

static bool IRAM_ATTR on_pool_ovf(adc_continuous_handle_t handle,
                                  const adc_continuous_evt_data_t *edata,
                                  void *user_data)
{
    (void)handle; (void)edata; (void)user_data;
    s_overflow_count++;
    return false;   /* no task woken */
}

static adc_continuous_handle_t adc_dma_init(void)
{
    adc_continuous_handle_t handle = NULL;

    adc_continuous_handle_cfg_t handle_cfg = {
        .max_store_buf_size = MAX_STORE_BUF_SIZE,
        .conv_frame_size    = CONV_FRAME_SIZE,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&handle_cfg, &handle));

    adc_digi_pattern_config_t pattern[NUM_CHANNELS] = {0};
    for (int i = 0; i < NUM_CHANNELS; i++) {
        pattern[i].atten     = ADC_ATTEN;
        pattern[i].channel   = s_channels[i] & 0x7;
        pattern[i].unit      = ADC_UNIT_1;          /* ADC1 only on ESP32-C3 (errata) */
        pattern[i].bit_width = ADC_BITWIDTH;
    }

    adc_continuous_config_t dig_cfg = {
        .pattern_num    = NUM_CHANNELS,
        .adc_pattern    = pattern,
        .sample_freq_hz = ADC_TOTAL_SAMPLE_FREQ_HZ,
        .conv_mode      = ADC_CONV_SINGLE_UNIT_1,
        .format         = ADC_DIGI_OUTPUT_FORMAT_TYPE2,   /* C3 output format */
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));

    adc_continuous_evt_cbs_t cbs = {
        .on_pool_ovf = on_pool_ovf,
    };
    ESP_ERROR_CHECK(adc_continuous_register_event_callbacks(handle, &cbs, NULL));

    return handle;
}

static bool adc_cali_init(adc_cali_handle_t *out)
{
    *out = NULL;
#if ADC_CALI_SCHEME_CURVE_FITTING_SUPPORTED
    adc_cali_curve_fitting_config_t cfg = {
        .unit_id  = ADC_UNIT_1,
        .atten    = ADC_ATTEN,
        .bitwidth = ADC_BITWIDTH,
    };
    if (adc_cali_create_scheme_curve_fitting(&cfg, out) == ESP_OK) {
        return true;
    }
#endif
    ESP_LOGW(TAG, "ADC calibration not available, printing raw values only");
    return false;
}

static int channel_index(uint32_t ch)
{
    for (int i = 0; i < NUM_CHANNELS; i++) {
        if ((uint32_t)s_channels[i] == ch) {
            return i;
        }
    }
    return -1;
}

void app_main(void)
{
    static uint8_t buf[CONV_FRAME_SIZE] __attribute__((aligned(4)));

    adc_cali_handle_t cali = NULL;
    bool cali_ok = adc_cali_init(&cali);

    adc_continuous_handle_t adc = adc_dma_init();
    ESP_ERROR_CHECK(adc_continuous_start(adc));

    ESP_LOGI(TAG, "Sampling ADC1_CH%d (GPIO0) + ADC1_CH%d (GPIO1) at %d Hz total",
             SIG_A_CHANNEL, SIG_B_CHANNEL, ADC_TOTAL_SAMPLE_FREQ_HZ);

    uint64_t sum[NUM_CHANNELS]   = {0};
    uint32_t count[NUM_CHANNELS] = {0};
    uint32_t invalid = 0;
    int64_t  next_print = esp_timer_get_time() + PRINT_PERIOD_US;

    while (1) {
        uint32_t ret_len = 0;
        /* Short timeout so the 100 ms print cadence stays accurate. */
        esp_err_t err = adc_continuous_read(adc, buf, sizeof(buf), &ret_len, 20);

        if (err == ESP_OK) {
            for (uint32_t i = 0; i + BYTES_PER_RESULT <= ret_len; i += BYTES_PER_RESULT) {
                const adc_digi_output_data_t *p = (const adc_digi_output_data_t *)&buf[i];
                uint32_t unit = p->type2.unit;
                uint32_t ch   = p->type2.channel;
                uint32_t data = p->type2.data;

                /* TYPE2 carries unit + channel per result: validate, do not rely on order. */
                if (unit != 0 /* ADC1 */ || ch >= SOC_ADC_CHANNEL_NUM(ADC_UNIT_1)) {
                    invalid++;
                    continue;
                }
                int idx = channel_index(ch);
                if (idx < 0) {
                    invalid++;
                    continue;
                }
                sum[idx]   += data;
                count[idx] += 1;
            }
        } else if (err != ESP_ERR_TIMEOUT) {
            ESP_LOGE(TAG, "adc_continuous_read failed: %s", esp_err_to_name(err));
        }

        int64_t now = esp_timer_get_time();
        if (now >= next_print) {
            next_print += PRINT_PERIOD_US;
            if (now >= next_print) {           /* fell behind: resync */
                next_print = now + PRINT_PERIOD_US;
            }

            for (int c = 0; c < NUM_CHANNELS; c++) {
                if (count[c] == 0) {
                    printf("ADC1_CH%d: no samples  ", s_channels[c]);
                    continue;
                }
                int avg_raw = (int)(sum[c] / count[c]);
                int mv = 0;
                if (cali_ok && adc_cali_raw_to_voltage(cali, avg_raw, &mv) == ESP_OK) {
                    printf("ADC1_CH%d: avg=%4d (%4d mV, n=%" PRIu32 ")  ",
                           s_channels[c], avg_raw, mv, count[c]);
                } else {
                    printf("ADC1_CH%d: avg=%4d (n=%" PRIu32 ")  ",
                           s_channels[c], avg_raw, count[c]);
                }
            }
            uint32_t ovf = s_overflow_count;
            printf("| invalid=%" PRIu32 " ovf=%" PRIu32 "\n", invalid, ovf);

            memset(sum, 0, sizeof(sum));
            memset(count, 0, sizeof(count));
            invalid = 0;
            s_overflow_count = 0;
        }
    }
}
```
