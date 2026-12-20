/* CP004 metrology qualification (fw/dlms_model.c physical
 * references). Scale: 100000 codes pk = 230 Vrms,
 * 45000 codes pk = 10 Arms, window 12800 samples / 2 s.
 * P sum for VA*cos(phi): 6400*100000*45000*(VA/2300) =
 * 2.88e13 at 2300 W. Energy/window = P/18000 centi-kWh.
 * Build: gcc -std=c99 -Wall -Wextra -O1 -g \
 *   -fsanitize=signed-integer-overflow,undefined \
 *   -fno-sanitize-recover=all -o /tmp/cp004_metrology_test \
 *   fw/cp004_metrology_test.c fw/dlms_model.c -lm */
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#include "dlms_model.h"
static int errors, checks;
#define CHECK(cond,msg) do{ checks++; \
  if(cond) printf("ok: %s\n",msg); \
  else {printf("FAIL: %s (line %d)\n",msg,__LINE__); errors++;} }while(0)
#define SUM_2300W 28800000000000LL
static double total_ckwh(int64_t reg, int64_t acc)
{
    return (double)reg + (double)acc / 72057594037927936.0; /* 2^56 */
}
static void feed(dlms_objects_t *o, int n, int64_t p, int64_t q,
                 uint32_t period, bool creep)
{
    for (int i = 0; i < n; i++)
        dlms_on_window(o, p, q, 12800, 0, 0, period, creep, false);
}
int main(void)
{
    dlms_objects_t o;
    /* PF1 import 2300 W, 100 windows = 200 s: 12.777... ckWh */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    feed(&o, 100, SUM_2300W, 0, 128, false);
    double e = total_ckwh(o.active_import, o.p_acc_imp);
    printf("  PF1 2300W x100win: %.6f ckWh expect %.6f\n",
           e, 2300.0 * 100 / 18000);
    CHECK(fabs(e - 2300.0 * 100 / 18000) < 0.001,
          "PF1 import energy physical");
    CHECK(o.active_export == 0 && o.reactive_import == 0,
          "PF1 no export/reactive leakage");
    /* Export + import/export transitions net exact */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    feed(&o, 50, SUM_2300W, 0, 128, false);
    feed(&o, 50, -SUM_2300W, 0, 128, false);
    CHECK(o.active_import == o.active_export
          && o.p_acc_imp == o.p_acc_exp,
          "import/export transition symmetric exact");
    /* PF0.5 lag with phase cal: measured vector rotated by
     * eps=3100+3491 urad (intrinsic + 0.2 deg sensor). */
    {
        double eps = 6591e-6, P = 1150, Q = 2300 * 0.8660254;
        double pm = (P * cos(eps) - Q * sin(eps)) / 2300 * SUM_2300W;
        double qm = (Q * cos(eps) + P * sin(eps)) / 2300 * SUM_2300W;
        dlms_init(&o); dlms_set_phase_cal(&o, 6591);
        feed(&o, 200, (int64_t)pm, (int64_t)qm, 128, false);
        double ep = total_ckwh(o.active_import, o.p_acc_imp);
        double eq = total_ckwh(o.reactive_import, o.q_acc_imp);
        printf("  PF0.5 cal: P %.4f expect %.4f, Q %.4f expect %.4f\n",
               ep, P * 200 / 18000, eq, Q * 200 / 18000);
        CHECK(fabs(ep - P * 200 / 18000) / (P * 200 / 18000) < 0.001,
              "PF0.5 lag P recovered with phase cal");
        CHECK(fabs(eq - Q * 200 / 18000) / (Q * 200 / 18000) < 0.001,
              "PF0.5 lag Q recovered with phase cal");
        /* Lead: Q negative -> reactive export */
        dlms_init(&o); dlms_set_phase_cal(&o, 6591);
        double qm2 = (-Q * cos(eps) + P * sin(eps)) / 2300 * SUM_2300W;
        double pm2 = (P * cos(eps) + Q * sin(eps)) / 2300 * SUM_2300W;
        feed(&o, 200, (int64_t)pm2, (int64_t)qm2, 128, false);
        CHECK(o.reactive_export > 0 && o.reactive_import == 0,
              "PF0.5 lead reactive export");
    }
    /* Frequency Q correction at 47.5 / 52.5 Hz (period EMA) */
    for (int k = 0; k < 2; k++) {
        double f = k ? 52.5 : 47.5;
        double d = 1.5707963 * (f / 50 - 1);   /* Q-delay rotation */
        double P = 1840, Q = 1380;             /* PF0.8 */
        /* documented convention (dlms_model.c 5bc):
         * Qm = Q cos(d) - P sin(d), Pm = P cos(d) + Q sin(d) */
        double pm = (P * cos(d) + Q * sin(d)) / 2300 * SUM_2300W;
        double qm = (Q * cos(d) - P * sin(d)) / 2300 * SUM_2300W;
        uint32_t period = (uint32_t)(6400 / f + 0.5);
        dlms_init(&o); dlms_set_phase_cal(&o, 0);
        feed(&o, 400, (int64_t)pm, (int64_t)qm, period, false);
        int64_t r0 = o.reactive_import; int64_t a0 = o.q_acc_imp;
        feed(&o, 100, (int64_t)pm, (int64_t)qm, period, false);
        double eq = total_ckwh(o.reactive_import - r0,
                               o.q_acc_imp - a0);
        printf("  f=%.1f period=%u Q %.4f expect %.4f\n",
               f, period, eq, Q * 100 / 18000);
        CHECK(fabs(eq - Q * 100 / 18000) / (Q * 100 / 18000) < 0.01,
              "off-frequency Q correction within 1%");
    }
    /* Harmonics additive: fundamental 1840 W + 3rd-harmonic
     * 115 W (V3=5% I3=10% in phase) + 5th 23 W */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    feed(&o, 100, SUM_2300W * 1978 / 2300, 0, 128, false);
    e = total_ckwh(o.active_import, o.p_acc_imp);
    CHECK(fabs(e - 1978.0 * 100 / 18000) < 0.01,
          "harmonic power sums additive");
    /* Low current fractional accumulation: 2.3 W, 10000 windows
     * = 1.2777 ckWh; no truncation at small sums */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    feed(&o, 10000, SUM_2300W / 1000, 0, 128, false);
    e = total_ckwh(o.active_import, o.p_acc_imp);
    printf("  2.3W x10000win: %.6f ckWh expect %.6f\n",
           e, 2.3 * 10000 / 18000);
    CHECK(fabs(e - 2.3 * 10000 / 18000) < 0.001,
          "low-current fractional accumulation");
    /* Creep: flag zeroes P; Q still accumulates (documented
     * semantics -- reactive creep at no load is an open spec
     * item, threshold unconfirmed, not invented here) */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    feed(&o, 100, SUM_2300W / 1000, SUM_2300W / 1000, 128, true);
    CHECK(o.active_import == 0 && o.p_acc_imp == 0,
          "creep flag suppresses active energy");
    printf("  creep Q accumulated: %.6f ckWh (open item)\n",
           total_ckwh(o.reactive_import, o.q_acc_imp));
    CHECK(o.reactive_import > 0 || o.q_acc_imp > 0,
          "creep Q behaviour documented (accumulates)");
    /* Gain: Q scaled in fw, P pre-scaled by RTL (gain 1.25) */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    dlms_set_gain_q14(&o, 20480);
    feed(&o, 100, SUM_2300W * 5 / 4, SUM_2300W, 128, false);
    CHECK(o.active_import == o.reactive_import
          && llabs(o.p_acc_imp - o.q_acc_imp) < (1LL << 40),
          "gain 1.25 P/Q consistent");
    /* Vrms/Irms/freq objects */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    uint64_t v2 = 12800ULL * 100000ULL * 100000ULL / 2;
    uint64_t i2 = 12800ULL * 45000ULL * 45000ULL / 2;
    dlms_on_window(&o, 0, 0, 12800, v2, i2, 128, false, false);
    printf("  vrms=%u mV irms=%u mA freq=%u cHz\n",
           o.vrms_mv, o.irms_ma, o.freq_cHz);
    CHECK(o.vrms_mv > 229000 && o.vrms_mv < 231000, "Vrms object");
    CHECK(o.irms_ma > 9900 && o.irms_ma < 10100, "Irms object");
    CHECK(o.freq_cHz == 5000, "freq object 50 Hz");
    dlms_on_window(&o, 0, 0, 12800, v2, i2, 122, false, false);
    printf("  freq period122: %u cHz (true 5250, quantised)\n",
           o.freq_cHz);
    /* Fault sums + saturation (sanitizer oracle) */
    dlms_init(&o); dlms_set_phase_cal(&o, 35000);
    o.active_import = INT64_MAX - 1;
    dlms_on_window(&o, INT64_MAX, INT64_MIN, 0xFFFFFFFFu,
                   UINT64_MAX, UINT64_MAX, 0, false, true);
    dlms_on_window(&o, INT64_MIN, INT64_MAX, 12800,
                   0, 0, 0xFFFFFFFFu, false, false);
    CHECK(o.active_import == INT64_MAX, "register saturates, no wrap");
    CHECK(o.p_acc_imp >= 0 && o.p_acc_imp < (1LL << 56)
          && o.q_acc_exp >= 0 && o.q_acc_exp < (1LL << 56),
          "remainder invariant under fault sums");
    /* Long-duration presentation wrap: internal int64 continues
     * past uint32 DLMS presentation (42.95 GWh) */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    o.active_import = 0xFFFFFFFFLL;
    feed(&o, 100, SUM_2300W, 0, 128, false);
    CHECK(o.active_import > 0xFFFFFFFFLL
          && (uint32_t)o.active_import < 100,
          "int64 register past uint32 presentation wrap");
    if (errors) printf("CP004 METROLOGY FAILURES: %d/%d\n",
                       errors, checks);
    else printf("CP004 METROLOGY ALL PASS (%d checks)\n", checks);
    return errors != 0;
}
