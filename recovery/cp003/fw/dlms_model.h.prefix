/* DLMS/COSEM object skeleton for the smart meter SoC (IS 15959).
 * Only the objects the metrology path feeds are modelled here.
 * Tariff (ToD), prepaid, load-profile storage and HDLC transport are
 * stubs with TODOs: they need product decisions before implementation. */
#ifndef DLMS_MODEL_H
#define DLMS_MODEL_H
#include <stdint.h>
#include <stdbool.h>

/* Energy registers are in units of 10^-2 kWh (DLMS scaler -2). */
typedef struct {
    int64_t  active_import;    /* 1.0.1.8.0.255  (A+)  */
    int64_t  active_export;    /* 1.0.2.8.0.255  (A-)  */
    int64_t  reactive_import;  /* 1.0.3.8.0.255  (R+)  */
    int64_t  reactive_export;  /* 1.0.4.8.0.255  (R-)  */
    uint32_t vrms_mv;          /* 1.0.32.7.0.255 */
    uint32_t irms_ma;          /* 1.0.31.7.0.255 */
    uint32_t freq_cHz;         /* 1.0.14.7.0.255 */
    bool     tamper;           /* event log entry on rising edge */
    uint32_t tamper_count;
    uint32_t window_seq;
    /* Fixed-point energy accumulators (units: 1e-2 kWh * 2^56). The
     * fractional remainder is carried here so sub-unit windows
     * (0.07 x 1e-2 kWh at 1840 W) are not truncated away. */
    int64_t  p_acc_imp;
    int64_t  p_acc_exp;
    int64_t  q_acc_imp;
    int64_t  q_acc_exp;
    /* Phase calibration (5bc): total fixed rotation error of the
     * measurement chain in microradians -- sensor (CT/shunt) phase
     * error + intrinsic Q-delay/HPF phase bias at 50 Hz (behavioural
     * default 3100 urad = 0.178 deg, OPTION_A_PART2.md). Factory cal
     * at PF0.5/50 Hz overwrites it with the measured total, so the
     * intrinsic term must not be added again. Range +-35000 urad
     * (+-2 deg) is ample for CT phase error. */
    int32_t  phase_cal_urad;
    uint32_t period_avg_q12; /* EMA of period_samples, Q12 (5bc) */
} dlms_objects_t;

/* Set factory phase-calibration coefficient (microradians, signed).
 * It is the total rotation eps of the measured (P,Q) vector:
 * intrinsic Q bias contributes +3100 urad, a current channel that
 * LEADS by phi (P reads high at lagging PF, OPTION_A_PART2 sign)
 * contributes -phi. Factory procedure adjusts it until P is exact
 * at PF0.5 lag / 50 Hz; the sign is found by that procedure, not
 * assumed from the sensor datasheet. Persisted by the factory procedure
 * (sec_store provisioning is the intended home; not yet wired). */
void dlms_set_phase_cal(dlms_objects_t *o, int32_t urad);

void dlms_init(dlms_objects_t *o);

/* Feed one completed metrology window. p_cal is already gain-scaled and
 * creep-zeroed by meter_post_serial; q_sum must be averaged with q_count.
 * window_seconds is the window length (2.0 s for WINDOW=12800 @ 6.4 kHz).
 * v2_sum/i2_sum are full 64-bit window sums of squared codes
 * (5y: the old uint32 parameters silently truncated them in the
 * caller); Vrms/Irms/freq objects are updated here. */
void dlms_on_window(dlms_objects_t *o,
                    int64_t p_cal_sum,   /* signed, code^2 * samples */
                    int64_t q_sum, uint32_t q_count,
                    uint64_t v2_sum, uint64_t i2_sum,
                    uint32_t period_samples,
                    bool creep, bool tamper);

#endif /* DLMS_MODEL_H */
