/* DLMS/COSEM object skeleton for the smart meter SoC (IS 15959).
 * Only the objects the metrology path feeds are modelled here.
 * Tariff (ToD), prepaid, load-profile storage and HDLC transport are
 * stubs with TODOs: they need product decisions before implementation. */
#ifndef DLMS_MODEL_H
#define DLMS_MODEL_H
#include <stdint.h>
#include <stdbool.h>

/* Energy registers are in units of 10^-2 kWh (DLMS scaler -2).
 * CP003-05: the first 72 bytes are the persisted meter-state
 * block (registers, remainders, phase, gain) in this exact order;
 * fw/meter_state.c copies it verbatim into the flash record
 * (little-endian field sequence) and static-asserts the offsets.
 * Do not reorder without bumping the record version. */
typedef struct {
    int64_t  active_import;    /* 1.0.1.8.0.255  (A+)  */
    int64_t  active_export;    /* 1.0.2.8.0.255  (A-)  */
    int64_t  reactive_import;  /* 1.0.3.8.0.255  (R+)  */
    int64_t  reactive_export;  /* 1.0.4.8.0.255  (R-)  */
    /* Fractional energy remainders (units: 1e-2 kWh * 2^56).
     * CP003-03 invariant: 0 <= acc < 2^56 at all times -- whole
     * 1e-2 kWh increments are transferred to the registers above
     * every window and only the remainder is retained, so sub-unit
     * windows are not truncated away and the accumulator cannot
     * overflow (pre-CP003 it grew unbounded and signed-overflowed
     * after ~1.28 kWh at 1840 W). Persist/restore must preserve
     * this invariant; dlms_on_window normalises a legacy value
     * with whole units still in it. */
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
    /* Gain calibration (CP003-05): Q14, 16384 = 1.0, same value
     * programmed into RTL M_GAIN_Q14 (which scales P in
     * meter_post_serial). Firmware scales Q by the same gain in
     * dlms_on_window -- pre-CP003 Q was unscaled, so any factory
     * gain != 1.0 made reactive energy inconsistent with active.
     * Valid range DLMS_GAIN_Q14_MIN..MAX (0.5..1.5, engineering
     * fence). CP004: cal_valid is true only when the calibration
     * portion was restored from a provisioned meter-state record
     * (fw/meter_state.h) -- energy validity alone never implies
     * it. Defaults (gain 1.0, phase 3100 urad) with
     * cal_valid=false are the defined uncalibrated state. The
     * gain/phase setters clear cal_valid: a changed calibration
     * needs explicit re-provisioning before it can persist. */
    uint16_t gain_q14;
    bool     cal_valid;
    bool     state_dirty; /* whole-unit increment since last
                             meter-state save (CP003-05 cadence) */
    /* --- end of persisted 72 B block --- */
    uint32_t vrms_mv;          /* 1.0.32.7.0.255 */
    uint32_t irms_ma;          /* 1.0.31.7.0.255 */
    uint32_t freq_cHz;         /* 1.0.14.7.0.255 */
    bool     tamper;           /* event log entry on rising edge */
    uint8_t  ms_status;        /* CP004 meter-state status (below);
                                  in former padding, size unchanged */
    uint8_t  ms_flags;         /* reserved diagnostic flags */
    uint32_t tamper_count;
    uint32_t window_seq;
    uint32_t period_avg_q12; /* EMA of period_samples, Q12 (5bc) */
} dlms_objects_t;

/* CP004 meter-state status (fw/meter_state.h): low 3 bits are
 * the outcome, high bits are evidence flags. Exposed in the
 * SRAM mailbox and DLMS diagnostic object 1.0.96.5.0.255
 * (manufacturer-specific, not an IS 15959 claim). */
#define MS_OK          0u  /* clean newest valid record / saved */
#define MS_BLANK       1u  /* no records, flash erased, no error */
#define MS_ROLLBACK    2u  /* older record loaded; newer unusable */
#define MS_NO_VALID    3u  /* records/errors present, none valid */
#define MS_REFUSED     4u  /* save/provision refused, nothing written */
#define MS_F_READERR   0x08u /* transport read failure in the log */
#define MS_F_TORN      0x10u /* torn (uncommitted) record present */
#define MS_F_CORRUPT   0x20u /* corrupt/garbage record present */
#define MS_F_CAL_UNPROVEN 0x40u /* cal rejected: legacy/invalid/range */
#define MS_F_CAL_REFUSED  0x80u /* periodic save refused cal activation */

#define DLMS_GAIN_Q14_ONE 16384u
#define DLMS_GAIN_Q14_MIN 8192u    /* 0.5x */
#define DLMS_GAIN_Q14_MAX 24576u   /* 1.5x */

/* Set factory phase-calibration coefficient (microradians, signed).
 * It is the total rotation eps of the measured (P,Q) vector:
 * intrinsic Q bias contributes +3100 urad, a current channel that
 * LEADS by phi (P reads high at lagging PF, OPTION_A_PART2 sign)
 * contributes -phi. Factory procedure adjusts it until P is exact
 * at PF0.5 lag / 50 Hz; the sign is found by that procedure, not
 * assumed from the sensor datasheet. Persisted in the meter-state
 * record (fw/meter_state.h, CP003-05). */
void dlms_set_phase_cal(dlms_objects_t *o, int32_t urad);

/* Set gain calibration (Q14). Returns false and leaves the old
 * value if outside DLMS_GAIN_Q14_MIN..MAX. Caller must also
 * program RTL M_GAIN_Q14 with the same value (main.c does at
 * boot from the restored record). */
bool dlms_set_gain_q14(dlms_objects_t *o, uint32_t gain_q14);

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
