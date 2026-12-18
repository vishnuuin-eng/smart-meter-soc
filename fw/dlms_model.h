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
} dlms_objects_t;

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
