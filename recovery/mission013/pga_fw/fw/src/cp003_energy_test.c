/* CP003-03/05 regression: energy accumulator overflow, fractional
 * carry, sign split/transitions, long-duration vs __int128 reference
 * (host harness only), register saturation, Q gain scaling.
 * Failing-first: against pre-CP003 dlms_model.c this aborts under
 * -fsanitize=signed-integer-overflow at window 1253 (1840 W sum
 * 23040000000000 / 2 s) and/or fails the remainder invariant.
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -g \
 *     -fsanitize=signed-integer-overflow,undefined \
 *     -fno-sanitize-recover=all -o /tmp/cp003_energy_test \
 *     fw/cp003_energy_test.c fw/dlms_model.c && /tmp/cp003_energy_test
 * (clang with the same flags is equivalent.) */
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include "dlms_model.h"

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s (line %d)\n", msg, __LINE__); errors++; } } while (0)

#define SUM_1840W 23040000000000LL   /* 1840 W, 2 s window (CP003-03) */
#define UNIT ((__int128)1 << 56)     /* 1 x 1e-2 kWh in acc units */

/* Exact per-window delta for a phase-identity window (phase cal 0,
 * period 128, sum multiple of 4096 so >>12<<12 in phase_correct is
 * lossless): delta = (sum>>8) * 81843. Reference in __int128. */
static __int128 ref_delta(int64_t sum_mag)
{
    return (__int128)(sum_mag >> 8) * 81843;
}

static void feed(dlms_objects_t *o, int64_t p, int64_t q)
{
    /* q_count=12800 => q_norm == q_sum exactly */
    dlms_on_window(o, p, q, 12800, 0, 0, 128, false, false);
}

static void init0(dlms_objects_t *o)
{
    dlms_init(o);
    dlms_set_phase_cal(o, 0);        /* identity rotation for oracle */
}

int main(void)
{
    /* 1. Overflow reproduction: 2000 windows at 1840 W.
     * Pre-fix: p_acc_imp grows unbounded, signed overflow at
     * window 1253 (acc 1252*7365870000000000 < 2^63-1 <
     * 1253*7365870000000000), ~1.28 kWh. */
    {
        dlms_objects_t o; init0(&o);
        for (int i = 0; i < 2000; i++) feed(&o, SUM_1840W, 0);
        __int128 tot = ref_delta(SUM_1840W) * 2000;
        printf("  2000x1840W: active_import=%lld p_acc_imp=%lld "
               "expect whole=%lld rem=%lld\n",
               (long long)o.active_import, (long long)o.p_acc_imp,
               (long long)(tot / UNIT), (long long)(tot % UNIT));
        CHECK(o.active_import == (int64_t)(tot / UNIT),
              "2000 windows whole units exact");
        CHECK(o.p_acc_imp == (int64_t)(tot % UNIT),
              "fractional accumulator retains only remainder");
        CHECK(o.p_acc_imp >= 0 && o.p_acc_imp < (1LL << 56),
              "remainder invariant 0 <= acc < 2^56");
        CHECK(o.active_export == 0 && o.reactive_import == 0 &&
              o.reactive_export == 0, "other registers untouched");
    }

    /* 2. Long duration + sign transitions vs __int128 reference.
     * Blocks of import/export P and import/export Q (separate
     * registers), ~2.2 years of 2 s windows in total, accelerated.
     * Sums are multiples of 4096 (phase-identity lossless). */
    {
        dlms_objects_t o; init0(&o);
        __int128 rp_i = 0, rp_e = 0, rq_i = 0, rq_e = 0;
        /* deterministic LCG magnitudes 0..~2x 1840 W sum */
        uint64_t s = 0x123456789abcdefULL;
        const int blocks = 24, per = 1500000;   /* 36M windows */
        for (int b = 0; b < blocks; b++) {
            for (int i = 0; i < per; i++) {
                s = s * 6364136223846793005ULL + 1442695040888963407ULL;
                int64_t mag = (int64_t)((s >> 33) % 11250000000ULL) << 12;
                int64_t p = (b & 1) ? -mag : mag;
                int64_t q = (b & 2) ? -(mag >> 1) : (mag >> 1);
                feed(&o, p, q);
                /* phase-identity still truncates sums to a multiple
                 * of 4096 (>>12<<12, existing fixed-point, relative
                 * 1.8e-10 at 1840 W); oracle replicates exactly */
                int64_t q_eff = (q >> 12) * 4096;
                if (p >= 0) rp_i += ref_delta(p); else rp_e += ref_delta(-p);
                if (q_eff >= 0) rq_i += ref_delta(q_eff);
                else rq_e += ref_delta(-q_eff);
            }
        }
        printf("  long: A+=%lld A-=%lld R+=%lld R-=%lld (36M windows)\n",
               (long long)o.active_import, (long long)o.active_export,
               (long long)o.reactive_import, (long long)o.reactive_export);
        CHECK(o.active_import   == (int64_t)(rp_i / UNIT) &&
              o.p_acc_imp       == (int64_t)(rp_i % UNIT), "A+ exact long");
        CHECK(o.active_export   == (int64_t)(rp_e / UNIT) &&
              o.p_acc_exp       == (int64_t)(rp_e % UNIT), "A- exact long");
        CHECK(o.reactive_import == (int64_t)(rq_i / UNIT) &&
              o.q_acc_imp       == (int64_t)(rq_i % UNIT), "R+ exact long");
        CHECK(o.reactive_export == (int64_t)(rq_e / UNIT) &&
              o.q_acc_exp       == (int64_t)(rq_e % UNIT), "R- exact long");
    }

    /* 3. No fractional loss: tiny sums accumulate exactly in the
     * remainder; a restored near-unit remainder crosses exactly. */
    {
        dlms_objects_t o; init0(&o);
        for (int i = 0; i < 1000000; i++) feed(&o, 4096, -4096);
        __int128 tot = ref_delta(4096) * 1000000;
        CHECK(o.active_import == (int64_t)(tot / UNIT) &&
              o.p_acc_imp == (int64_t)(tot % UNIT), "tiny P no frac loss");
        CHECK(o.reactive_export == (int64_t)(tot / UNIT) &&
              o.q_acc_exp == (int64_t)(tot % UNIT), "tiny Q no frac loss");
        /* restored remainder (power-fail persistence boundary) */
        o.p_acc_imp = (1LL << 56) - (int64_t)ref_delta(SUM_1840W) / 2;
        int64_t before = o.active_import;
        feed(&o, SUM_1840W, 0);
        __int128 tot2 = (UNIT - ref_delta(SUM_1840W) / 2)
                      + ref_delta(SUM_1840W);
        CHECK(o.active_import - before == (int64_t)(tot2 / UNIT) &&
              o.p_acc_imp == (int64_t)(tot2 % UNIT),
              "restored remainder crosses unit exactly");
        /* legacy/corrupt acc with whole units still in it is
         * normalised, not double counted or overflowed */
        o.p_acc_imp = (5LL << 56) + 12345;
        before = o.active_import;
        feed(&o, 0, 0);
        CHECK(o.active_import - before == 5 && o.p_acc_imp == 12345,
              "legacy whole-in-acc normalised");
    }

    /* 4. Adversarial / fault sums: no signed or intermediate
     * overflow (sanitizer is the oracle), defined saturation. */
    {
        dlms_objects_t o; init0(&o);
        feed(&o, INT64_MAX, INT64_MIN);
        feed(&o, INT64_MIN, INT64_MAX);
        feed(&o, -1, 1);
        dlms_on_window(&o, SUM_1840W, INT64_MIN, 1, UINT64_MAX,
                       UINT64_MAX, 0, false, false);
        dlms_on_window(&o, SUM_1840W, SUM_1840W, 0xFFFFFFFFu, 0, 0,
                       0xFFFFFFFFu, false, false);
        CHECK(o.p_acc_imp >= 0 && o.p_acc_imp < (1LL << 56) &&
              o.p_acc_exp >= 0 && o.p_acc_exp < (1LL << 56) &&
              o.q_acc_imp >= 0 && o.q_acc_imp < (1LL << 56) &&
              o.q_acc_exp >= 0 && o.q_acc_exp < (1LL << 56),
              "fault sums: remainder invariant holds");
        /* register saturation, never signed wrap */
        o.active_import = INT64_MAX - 1;
        for (int i = 0; i < 100; i++) feed(&o, SUM_1840W, 0);
        CHECK(o.active_import == INT64_MAX, "register saturates at INT64_MAX");
    }

    /* 5. Creep: P zeroed even after rotation; Q unaffected by the
     * creep flag (documented existing semantics). Engineering
     * values only -- no regulatory threshold is asserted here. */
    {
        dlms_objects_t o; dlms_init(&o);   /* default phase cal */
        dlms_on_window(&o, SUM_1840W, 0, 12800, 0, 0, 128, true, false);
        CHECK(o.active_import == 0 && o.p_acc_imp == 0 &&
              o.p_acc_exp == 0, "creep window adds no active energy");
    }

    printf(errors ? "CP003 ENERGY FAILURES: %d\n" : "CP003 ENERGY ALL PASS\n",
           errors);
    return errors != 0;
}
