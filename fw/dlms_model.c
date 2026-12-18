#include "dlms_model.h"

/* Code->physical scale factors, derived from the stimulus scaling
 * used by every metrology testbench (robustness_v4.py, tb_soc_fw.v):
 * 100000 codes peak = 230 Vrms, 45000 codes peak = 10 Arms, i.e.
 * V_CODES_PER_VOLT = 100000/(230*sqrt2) = 307.44 and
 * I_CODES_PER_AMP  =  45000/( 10*sqrt2) = 3181.98.
 * Milestone 5y fix: the old placeholder 434 (=100000/230.4, RMS
 * volts where peak belongs) understated energy by 1/sqrt2 (-29%).
 * These constants are the factory-calibration defaults; the AFE
 * divider/CT ratio must reproduce them or GAIN_Q14 absorbs the
 * residual at calibration. */

/* Energy per window, fixed point (no soft-float on the RV32IMC core —
 * PPA: avoids ~2-4 KB of libgcc float code in ROM and slow ISR paths).
 * E[1e-2 kWh] = sum * w_s / (N * VCPV * ICPA * 3.6e6) * 100
 *   w_s = 2.0 s window (WINDOW=12800 @ 6.4 kHz), N = 12800 samples.
 * k = 4.43673e-15 (1e-2 kWh per code^2*sample, with the 5y scale
 * factors above); K_Q64 = round(k*2^64) = 81843. Accumulate
 * (sum >> 8) * K_Q64 in 1e-2 kWh * 2^56 units (the >>8 keeps the
 * int64 product in range: full-scale |sum| ~2.2e14 -> product
 * ~7e16 << 9.2e18). Cross-check: 1840 W window sum 2.304e13 ->
 * 0.1022 x 1e-2 kWh per 2 s window, exact. */
#define ENERGY_K_Q64 81843LL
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

/* 64/32 unsigned division, shift-subtract. PPA: pulling libgcc
 * __divdi3/__udivdi3 costs ~2.4 KB of ROM (and __divdi3 reads a
 * __clz_tab in ROM, which this SoC's data bus cannot see -- loads
 * below SRAM return 0xDEADBEEF). Two divisions per 2 s window do
 * not need library speed. */
static uint64_t div64_32(uint64_t n, uint32_t d)
{
    uint64_t q = 0, r = 0, bit = 1ull << 63;
    while (bit > n) bit >>= 1;    /* skip leading zeros (~18 of 64) */
    for (; bit; bit >>= 1) {
        r = (r << 1) | ((n & bit) ? 1u : 0u);
        if (r >= d) { r -= d; q |= bit; }
    }
    return q;
}

/* Integer sqrt (bit-by-bit, 32 iterations, once per 2 s window --
 * PPA: no libgcc soft-float sqrt in ROM). */
static uint64_t isqrt64(uint64_t x)
{
    uint64_t r = 0, bit = 1ull << 62;
    while (bit > x) bit >>= 2;
    while (bit) {
        if (x >= r + bit) { x -= r + bit; r = (r >> 1) + bit; }
        else r >>= 1;
        bit >>= 2;
    }
    return r;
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
                    uint64_t v2_sum, uint64_t i2_sum,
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
        uint64_t q_mag = div64_32(q_sum >= 0 ? (uint64_t)q_sum
                                             : (uint64_t)-q_sum, q_count);
        int64_t q_norm = (int64_t)(q_mag * 12800u);  /* normalise to window */
        if (q_sum < 0) q_norm = -q_norm;
        if (q_norm >= 0) o->reactive_import  += energy_add(&o->q_acc_imp, q_norm);
        else             o->reactive_export += energy_add(&o->q_acc_exp, -q_norm);
    }

    /* Instantaneous objects (5y). Mean-square over the 12800-sample
     * window, integer sqrt, then code->physical:
     *   mV per code = 1000/307.44 = 3.25269, mA per code =
     *   1000/3181.98 = 0.31427. Frequency from the last-cycle period
     *   (128 samples @ 6.4 kHz = 50.00 Hz; 1-sample quantisation is
     *   0.39 Hz -- averaging period over the window in RTL is the
     *   known refinement if IS 15959 accuracy needs it). */
    o->vrms_mv  = (uint32_t)div64_32(isqrt64(div64_32(v2_sum, 12800u)) * 325269u, 100000u);
    o->irms_ma  = (uint32_t)div64_32(isqrt64(div64_32(i2_sum, 12800u)) * 31427u, 100000u);
    o->freq_cHz = period_samples ? (640000u / period_samples) : 0u;
    /* TODO: load-profile capture every 15 min (1.0.99.1.0.255). */
    /* TODO: tariff/ToD split of active_import (1.0.1.8.1..4.255). */
}
