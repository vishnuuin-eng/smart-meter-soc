/* Host test for phase + Q-frequency correction (5bc).
 * Independent double-precision oracle: measured (Pm,Qm) is the true
 * (P,Q) rotated by eps = intrinsic - sensor_lead - (pi/2)(f/50-1)
 * (sensor phase positive = current leads, per OPTION_A_PART2:
 * +0.2 deg gives P +0.604% at PF0.5 lag),
 * per OPTION_A_PART2.md signs (Q reads -1.70% at 51 Hz PF0.5 lag,
 * +0.41% at 50 Hz PF0.8 lag from the 3100 urad intrinsic term).
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/meter_cal_test \
 *       fw/meter_cal_test.c fw/dlms_model.c -lm && /tmp/meter_cal_test */
#include <stdio.h>
#define PI_D 3.14159265358979323846
#include <math.h>
#include "dlms_model.h"

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

/* Feed n identical windows; return accumulated P/Q in 1e-2 kWh
 * (fractional, from the fixed-point accumulators). Window sums use
 * S = 2.304e13 code^2*samples ~ 1840 VA (tb_soc_fw scale). */
static void run(double pf, int lag, double freq, double sensor_deg,
                int32_t cal_urad, int n, double *p_out, double *q_out)
{
    dlms_objects_t o; dlms_init(&o);
    if (cal_urad != 999999) dlms_set_phase_cal(&o, cal_urad);
    double S = 2.3044588601665e13;
    double P = S * pf, Q = S * sqrt(1 - pf * pf) * (lag ? 1 : -1);
    double eps = -sensor_deg * PI_D / 180.0 + 0.0031
               - (PI_D / 2) * (freq / 50.0 - 1);
    int64_t pm = (int64_t)(P * cos(eps) - Q * sin(eps));
    int64_t qm = (int64_t)(Q * cos(eps) + P * sin(eps));
    /* period_samples quantised like RTL; dither between neighbours
     * in proportion to the fractional part, as zero-crossing phase
     * does in service, so the firmware EMA can converge. */
    double period = 6400.0 / freq;
    /* CP003-03: accumulators hold only the fractional remainder;
     * total = whole register * 2^56 + remainder. */
    __int128 p0 = 0, q0 = 0;
    for (int i = 0; i < n + 100; i++) {  /* 100 warm-up: period EMA */
        if (i == 100) {
            p0 = ((__int128)o.active_import - o.active_export) * ((__int128)1 << 56)
               + o.p_acc_imp - o.p_acc_exp;
            q0 = ((__int128)o.reactive_import - o.reactive_export) * ((__int128)1 << 56)
               + o.q_acc_imp - o.q_acc_exp;
        }
        double frac = period - (int)period;
        uint32_t per = (uint32_t)period + ((i % 100) < frac * 100 ? 1 : 0);
        dlms_on_window(&o, pm, qm, 12800, 0, 0, per, false, false);
    }
    double unit = 72057594037927936.0;  /* 2^56 */
    __int128 ptot = ((__int128)o.active_import - o.active_export) * ((__int128)1 << 56)
                  + o.p_acc_imp - o.p_acc_exp;
    __int128 qtot = ((__int128)o.reactive_import - o.reactive_export) * ((__int128)1 << 56)
                  + o.q_acc_imp - o.q_acc_exp;
    *p_out = (double)(ptot - p0) / unit;
    *q_out = (double)(qtot - q0) / unit;
    /* store true values in globals via statics below */
    extern double true_p, true_q;
    true_p = P; true_q = Q;
    (void)n;
}
double true_p, true_q;

/* Expected centi-kWh per window for a true sum: sum * 4.43673e-15 */
static double expect(double sum, int n) { return sum * 4.43673e-15 * n; }

int main(void)
{
    double p, q; int n = 200;

    /* 1: intrinsic bias only, 50 Hz PF0.8 lag, default cal.
     * Uncorrected Q err would be +0.41%. */
    run(0.8, 1, 50.0, 0.0, 999999, n, &p, &q);
    printf("  50Hz PF0.8: P err %.4f%% Q err %.4f%%\n",
           100*(p/expect(true_p,n)-1), 100*(q/expect(true_q,n)-1));
    CHECK(fabs(p/expect(true_p,n)-1) < 0.0002, "50Hz PF0.8 P corrected");
    CHECK(fabs(q/expect(true_q,n)-1) < 0.0005, "50Hz PF0.8 Q intrinsic bias removed");

    /* 2: frequency sweep PF0.5 lag (uncorrected Q: +4.05% @47.5,
     * -4.99% @52.5 per OPTION_A_PART2). */
    double freqs[4] = {47.5, 49.0, 51.0, 52.5};
    for (int i = 0; i < 4; i++) {
        run(0.5, 1, freqs[i], 0.0, 999999, n, &p, &q);
        printf("  %.1fHz PF0.5: P err %.4f%% Q err %.4f%%\n", freqs[i],
               100*(p/expect(true_p,n)-1), 100*(q/expect(true_q,n)-1));
        CHECK(fabs(q/expect(true_q,n)-1) < 0.002, "Q freq correction <0.2%");
        CHECK(fabs(p/expect(true_p,n)-1) < 0.0005, "P unaffected by freq");
    }

    /* 3: sensor phase +0.2 deg, factory cal = intrinsic + sensor.
     * Uncorrected P err +0.604% at PF0.5. */
    run(0.5, 1, 50.0, 0.2, 3100 - 3491, n, &p, &q);
    printf("  sensor 0.2deg cal'd: P err %.4f%% Q err %.4f%%\n",
           100*(p/expect(true_p,n)-1), 100*(q/expect(true_q,n)-1));
    CHECK(fabs(p/expect(true_p,n)-1) < 0.0002, "phase cal removes 0.604% P err");

    /* 4: same sensor, no factory cal (default) -> error remains,
     * proving the coefficient is what does the work. */
    run(0.5, 1, 50.0, 0.2, 999999, n, &p, &q);
    printf("  sensor 0.2deg uncal'd: P err %.4f%%\n",
           100*(p/expect(true_p,n)-1));
    CHECK(p/expect(true_p,n)-1 > 0.005, "uncalibrated sensor error present");

    /* 5: lead PF, export P, creep guard. */
    run(0.5, 0, 51.0, 0.0, 999999, n, &p, &q);
    CHECK(fabs(q/expect(true_q,n)-1) < 0.002, "lead Q freq correction");
    {
        dlms_objects_t o; dlms_init(&o);
        dlms_on_window(&o, 0, (int64_t)1e13, 12800, 0, 0, 128, true, false);
        CHECK(o.p_acc_imp == 0 && o.p_acc_exp == 0, "creep P stays zero");
    }
    /* 6: cal clamp */
    {
        dlms_objects_t o; dlms_init(&o);
        dlms_set_phase_cal(&o, 100000);
        CHECK(o.phase_cal_urad == 35000, "phase cal clamped to 2 deg");
    }
    printf(errors ? "FAILURES: %d\n" : "ALL PASS\n", errors);
    return errors != 0;
}
