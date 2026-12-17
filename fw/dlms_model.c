#include "dlms_model.h"

/* TODO(calibration): code->physical scale factors from the AFE design.
 * v_code = V * V_CODES_PER_VOLT, i_code = I * I_CODES_PER_AMP.
 * Energy per window (kWh) = sum * (1/(VCPV*ICPA)) * window_seconds / 3.6e6 */
#define V_CODES_PER_VOLT  434.0    /* placeholder: 100000 codes / 230.4 Vpk */
#define I_CODES_PER_AMP   3182.0   /* placeholder: 45000 codes / 14.14 Apk  */

void dlms_init(dlms_objects_t *o)
{
    *o = (dlms_objects_t){0};
}

void dlms_on_window(dlms_objects_t *o,
                    int64_t p_cal_sum,
                    int64_t q_sum, uint32_t q_count,
                    uint32_t v2_sum, uint32_t i2_sum,
                    uint32_t period_samples,
                    bool creep, bool tamper)
{
    (void)creep; /* p_cal already zeroed by hardware on creep */
    o->window_seq++;

    if (tamper && !o->tamper) {
        o->tamper_count++;   /* TODO: append to COSEM event log (1.0.98.11.0.255) */
    }
    o->tamper = tamper;

    /* Energy accumulation (sign split import/export). Window = 2 s. */
    const double w_s = 2.0;
    double k = w_s / (V_CODES_PER_VOLT * I_CODES_PER_AMP * 3.6e6) * 100.0; /* -> 1e-2 kWh */
    if (p_cal_sum >= 0) o->active_import  += (int64_t)(p_cal_sum * k);
    else                o->active_export += (int64_t)(-p_cal_sum * k);

    if (q_count > 0) {
        int64_t q_avg = q_sum / (int64_t)q_count * 12800; /* normalise to window */
        if (q_avg >= 0) o->reactive_import  += (int64_t)(q_avg * k);
        else            o->reactive_export += (int64_t)(-q_avg * k);
    }

    /* TODO: Vrms/Irms/freq from v2_sum/i2_sum/period with calibration. */
    (void)v2_sum; (void)i2_sum; (void)period_samples;
    /* TODO: load-profile capture every 15 min (1.0.99.1.0.255). */
    /* TODO: tariff/ToD split of active_import (1.0.1.8.1..4.255). */
}
