#include "dlms_model.h"

/* TODO(calibration): code->physical scale factors from the AFE design.
 * v_code = V * V_CODES_PER_VOLT, i_code = I * I_CODES_PER_AMP.
 * Placeholder values below (100000 codes / 230.4 V, 45000 codes / 14.14 A
 * peak) are off by ~sqrt(2) in voltage (RMS used where peak belongs);
 * replace with AFE-derived constants at calibration. */
#define V_CODES_PER_VOLT  434
#define I_CODES_PER_AMP   3182

/* Energy per window, fixed point (no soft-float on the RV32IMC core —
 * PPA: avoids ~2-4 KB of libgcc float code in ROM and slow ISR paths).
 * E[1e-2 kWh] = sum * w_s / (N * VCPV * ICPA * 3.6e6) * 100
 *   w_s = 2.0 s window (WINDOW=12800 @ 6.4 kHz), N = 12800 samples.
 * k = 3.14288e-15 (1e-2 kWh per code^2*sample); K_Q64 = round(k*2^64)
 * = 57960. Accumulate (sum >> 8) * K_Q64 in 1e-2 kWh * 2^56 units
 * (the >>8 keeps the int64 product in range: max |sum| ~2.4e13 for
 * WINDOW=12800 -> product ~5.4e15 << 9.2e18). */
#define ENERGY_K_Q64 57960LL
#define ENERGY_SHIFT 56

/* Add a non-negative window sum to a scaled accumulator; returns the
 * whole 1e-2 kWh increment (fraction carried in *acc). */
static int64_t energy_add(int64_t *acc, int64_t sum)
{
    int64_t delta = (sum >> 8) * ENERGY_K_Q64;   /* 1e-2 kWh * 2^56 */
    int64_t before = *acc >> ENERGY_SHIFT;
    *acc += delta;
    return (*acc >> ENERGY_SHIFT) - before;
}

void dlms_init(dlms_objects_t *o)
{
    uint32_t *p = (uint32_t *)o;
    uint32_t *end = (uint32_t *)((char *)o + sizeof(*o));
    while (p < end) *p++ = 0u;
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
    if (p_cal_sum >= 0) o->active_import  += energy_add(&o->p_acc_imp, p_cal_sum);
    else                o->active_export += energy_add(&o->p_acc_exp, -p_cal_sum);

    if (q_count > 0) {
        int64_t q_norm = q_sum / (int64_t)q_count * 12800; /* normalise to window */
        if (q_norm >= 0) o->reactive_import  += energy_add(&o->q_acc_imp, q_norm);
        else             o->reactive_export += energy_add(&o->q_acc_exp, -q_norm);
    }

    /* TODO: Vrms/Irms/freq from v2_sum/i2_sum/period with calibration. */
    (void)v2_sum; (void)i2_sum; (void)period_samples;
    /* TODO: load-profile capture every 15 min (1.0.99.1.0.255). */
    /* TODO: tariff/ToD split of active_import (1.0.1.8.1..4.255). */
}
