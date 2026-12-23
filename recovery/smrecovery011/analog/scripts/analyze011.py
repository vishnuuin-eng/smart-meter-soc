#!/usr/bin/env python3
"""SM-RECOVERY-011 compiler + analytic PGA correction. No ngspice."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
batches = {p.name: json.loads(p.read_text()) for p in sorted(HERE.glob("results_*.json"))}
ledger = json.loads((HERE/"ledger.json").read_text())
# corrected PGA sizing Cf=1p (gain8): rescale measured gain-10.666 noise estimate
g_meas, g_tgt = 10.6659, 8.0
chop_est, alias_est = 0.3502, 0.3303
chop8 = chop_est*g_meas/g_tgt
alias8 = alias_est*(g_meas/g_tgt)*math.sqrt(0.75)  # ENBW ~ Cf ratio
pga8 = math.hypot(chop8, alias8)
total8 = math.hypot(pga8, 3.25/g_tgt)
analytic = {
 "pga_corrected_sizing": {
  "Cs_pF": 8, "Cf_pF": 1.0, "Csv_pF": 0.25, "gain": 8.0,
  "injection_dout_per_dsv": -0.25,
  "note": "Csv to AC-ground sv is shunt at n1, not feedback: gain=Cs/Cf. "
          "010 Cf0.75+Csv0.25=1p accounting was wrong; measured gain 10.666=8/0.75 confirms."},
 "pga_noise_rescaled_est_uV": {
  "chopped_est": round(chop8,4), "alias_est": round(alias8,4),
  "pga_nd_est": round(pga8,4), "total_nd_est": round(total8,4),
  "sndr20_est_dB": round(20*math.log10(20/math.sqrt(2)*1000/total8),2),
  "vs_max_0p684": "PASS est marginal", "vs_pref_0p50": "FAIL est",
  "note": "ESTIMATE rescaled from measured gain-10.666 AC/noise deck; "
          "CHOPPED_NOISE_BLOCKED (no PSS/PNoise), flicker/chop-switch/MOS-switch "
          "noise not included. Not SNDR qualification."},
 "digital_servo_requirements": {
  "sv_span_for_0p5V_out_correction_V": 2.0,
  "sv_LSB_for_4uV_inref_offset_uV": 128,
  "dsv_dt_at_1pA_leak_V_per_s": 4.0,
  "update_interval_for_100uV_out_disturbance_at_1pA_us": 100,
  "update_interval_at_10pA_us": 10,
  "startup": "reset switch across Cf + sv preset mandatory; measured ff125 tran "
             "without DC path railed at 0.31V (FAIL retained)"},
 "nb_diode_stack": {
  "circuit": "pfet mirror w10 gate=pb_tail (12uA) -> Rnb 21k -> diode nfet w11/l7.9 m2; Cnb 10pF",
  "nb_eq": "Vgs_diode(12uA) + 12uA*21k = Vgs + 0.252V",
  "adder_current_uA": 12, "cnb_pF": 10,
  "risks": "ideal resistor (poly tempco/process unmodeled), ideal chop switches, "
           "no mismatch MC, bias-ref current variation, Cnb area (~5k um2 MIM est), "
           "nb ripple 29-58mV pkpk measured"},
}
results = {
 "schema": "smrecovery011/analog/1.0",
 "budget": {"cap_ngspice": 24, "spent": len(ledger),
   "basis": "shared cap per task, all invocations incl invalid/failed counted"},
 "ledger": ledger, "batches": batches, "analytic": analytic,
 "verdicts": {
  "chopper": "PASS all 5 corners measured: inI2 + diode-tracking nb (R21k+Cnb10p): "
    "tt +187uV 0.889mW, ss125 +298 0.784, ff125 +408 0.971, ff-40 +434 0.970, "
    "ss-40 +251 0.802; gate |D|<=500uV. Worst margin ff-40 66uV. Constant-nb "
    "window too narrow (ff-40 fails 1.216, ss-40 fails <=1.15); OTA-follower "
    "buffer FAIL ff125 (+887, nb pkpk 1.22V). MC/mismatch/MOS switches unmeasured.",
  "pga_servo_sign": "Analog cap-injection servo loop sign is positive as drawn; "
    "input swap gives identical AC (ideal integrator transfer unchanged, OTA "
    "feedback becomes positive) - 010 sign-fix hypothesis disproved. Ldc AC trick "
    "also invalid (peaking is Ldc impedance). Fix: digital charge-packet servo "
    "(sv AC-ground) + Cf corrected 0.75->1pF for gain8.",
  "GAIN": "Measured 10.666 flat 1-5kHz as sized (Cs8/Cf0.75); corrected Cf1p "
    "gain8 analytic, not re-measured (cap spent).",
  "NOISE_EST": "inoise@102.4k 15.66nV/rtHz measured; rescaled gain-8 pga_nd "
    "est ~0.60uV (<0.684 max, >0.50 pref). CHOPPED_NOISE_BLOCKED retained.",
  "STARTUP_LEAKAGE": "FAIL as drawn: ff125 chopped tran +1pA, no DC path/reset, "
    "out railed 0.31V, ripple 6.9-8.5mVpp; leakage droop not separable. Reset+sv "
    "preset mandatory; servo update-rate requirements analytic.",
  "CHOPPED_NOISE_BLOCKED": True, "SNDR_NOT_QUALIFIED": True},
}
(HERE/"results.json").write_text(json.dumps(results, indent=1))
print(json.dumps(analytic, indent=1)); print("ledger", len(ledger), "/24")
