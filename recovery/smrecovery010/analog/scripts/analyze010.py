#!/usr/bin/env python3
"""SM-RECOVERY-010 analytic comparisons + results.json compiler. No ngspice."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
k, T = 1.380649e-23, 300.0
Cf, Cs, G = 1e-12, 8e-12, 8.0

def rf_noise_uV(Rf, f1, f2):
    # i_n=sqrt(4kT/Rf); Vout=i_n*|Rf||1/(jwCf)|; in-ref /G. Numeric integral.
    import numpy as np
    f = np.logspace(math.log10(f1), math.log10(f2), 20000)
    z = 1/np.sqrt((1/Rf)**2 + (2*math.pi*f*Cf)**2)
    psd = (4*k*T/Rf) * z**2 / G**2
    return float(np.sqrt(np.trapz(psd, f))*1e6)

analytic = {}
# --- PGA feedback options ---
analytic["larger_Rf"] = {
  "table": {f"{Rf:.0e}": {"noise_40_500_uV": round(rf_noise_uV(Rf,40,500),3),
                          "noise_10_500_uV": round(rf_noise_uV(Rf,10,500),3),
                          "fc_Hz": round(1/(2*math.pi*Rf*Cf),3),
                          "offset_out_mV_at_63fA": round(63e-15*Rf*1e3,2),
                          "offset_out_mV_at_1pA": round(1e-12*Rf*1e3,1)}
            for Rf in (1e11, 1e12, 2.4e12, 1e13)},
  "note": "DC pump/leakage current at n1 is NOT measured: 009 offset 6.28mV "
          "across 100G implies only 63fA if it were DC current (it is chop-ripple "
          "mean, so even that is not a pump measurement); 010 reset ramp "
          "0.52mV/us would imply 520pA steady, incompatible with 009 (would need "
          "52V across Rf) => ramp is step-recovery transient, not steady droop. "
          "Steady droop rate unmeasured (cap spent). Rf=2.4T noise 0.25uV but "
          "1pA leakage => 2.4V offset; pseudo-R leakage at 125C unmeasured. "
          "Tradeoff unresolved, not proven FAIL."}
analytic["periodic_reset"] = {
  "kT_Cf_out_uVrms": round(math.sqrt(k*T/Cf)*1e6,1),
  "kT_Cf_inref_uVrms": round(math.sqrt(k*T/Cf)/G*1e6,2),
  "post_step_ramp_out_mV_per_us_measured_transient": 0.52,
  "reset_period_for_0p5mV_if_ramp_were_steady_us_NOT_steady_droop": round(0.5/0.52,2),
  "sc_rate_reset_noise_in_500Hz_uV_if_fs819k": round(math.sqrt(k*T/Cf)/G*1e6*math.sqrt(500/409600),3),
  "note": "Per-reset kT/C 8uV in-ref (digital offset tracking mandatory if "
          "reset in-band). Steady droop between resets UNMEASURED: post-step ramp "
          "is transient recovery (see larger_Rf note), pre-step mean/ripple match "
          "009. Reset every ADC cycle = SC PGA architecture change; sampled kT/C "
          "in 500Hz then ~0.28uV analytic, MOS charge injection unmeasured "
          "(ideal switches). Occasional reset + offset tracking remains viable "
          "pending droop/leakage measurement at 125C."}
def rinj_noise_uV(Rinj, f1=40, f2=500):
    import numpy as np
    f = np.logspace(math.log10(f1), math.log10(f2), 20000)
    psd = (4*k*T/Rinj) / (2*math.pi*f*Cf)**2 / G**2   # current into n1, out via Cf
    return float(np.sqrt(np.trapz(psd, f))*1e6)
analytic["dc_servo_resistive_injection"] = {
  "Rinj_table_uV_40_500": {f"{r:.0e}": round(rinj_noise_uV(r),3) for r in (1e8,3e8,1e9)},
  "sv_offset_mV_at_1pA_Rinj1e8": round(1e-12*1e8*1e3,3),
  "loop_corner_Hz_Rin100M_Cint100p_Csv_ratio": round((0.25/0.75)/(2*math.pi*1e8*100e-12),2),
  "note": "Injection-element current noise at n1 is fundamental: Vout=i_n*Zf, "
          "Zf(50Hz)=3.18Gohm, so Rinj100M (12.9fA/rtHz) => 38.8uV in-ref "
          "40-500Hz FAIL; need i_n<~0.1fA/rtHz (Rinj~T-ohm, same as Rf problem) "
          "or capacitive injection (noiseless, but cannot supply steady DC: sv "
          "ramps at I_pump/Csv, 0.25V/s per 63fA, needs periodic re-centering) "
          "or deterministic charge-packet digital servo. 010 screened cap-"
          "injection servo as drawn: gain FAIL sign/loop (correct: servo OTA "
          "inp=ns inn=vcm). Servo amp 1/8 bias idd adder ~+18uA measured OP. "
          "Rin100M/Cint100p area impractical (Cint MOS ~20k um2 est, Rin poly) "
          "-> SC integrator or digital servo. Cap scaling Cs32p/Cf4p divides "
          "Rf/injection noise and droop by 4 at 4x cap area: real lever."}
analytic["sc_feedback"] = {
  "Csc_for_Req2p4T_at_102p4k_fF": round(1/(102400*2.4e12)*1e15,4),
  "Csc_for_Req2p4T_at_1p6k_fF": round(1/(1600*2.4e12)*1e15,3),
  "note": "SC resistor across Cf needs sub-fF cap for T-ohm equivalent: FAIL "
          "parasitics/kT-C. SC integrator inside a servo loop is different and viable."}

# --- sensor-to-ADC mapping, 230V 10(60)A ---
def shunt(R):
    return {"R_uohm": R*1e6,
      "Vpk_mV_at_10A": round(10*math.sqrt(2)*R*1e3,2),
      "Vpk_mV_at_60A": round(60*math.sqrt(2)*R*1e3,2),
      "Vpk_mV_at_0p5A": round(0.5*math.sqrt(2)*R*1e3,3),
      "P_W_at_60A": round(60**2*R,3), "P_W_at_10A": round(10**2*R,4),
      "I_rms_for_20mVpk_A": round(0.020/math.sqrt(2)/R,2),
      "PGA8_out_Vpk_at_60A": round(60*math.sqrt(2)*R*8,3)}
def ct(N, Rb):
    return {"ratio": f"{N}:1", "Rb_ohm": Rb,
      "Vpk_mV_at_10A": round(10/N*Rb*math.sqrt(2)*1e3,2),
      "Vpk_mV_at_60A": round(60/N*Rb*math.sqrt(2)*1e3,2),
      "P_burden_mW_at_60A": round((60/N)**2*Rb*1e3,2),
      "I_rms_for_20mVpk_A": round(0.020/math.sqrt(2)*N/Rb,2)}
analytic["sensor_mapping_230V_10_60A"] = {
  "shunt": [shunt(r) for r in (100e-6, 250e-6, 500e-6, 1e-3)],
  "ct": [ct(1000,0.33), ct(1000,1.0), ct(2000,1.0), ct(2500,2.0)],
  "voltage_channel": {"230Vrms_pk_V": round(230*math.sqrt(2),1),
    "divider_ratio_for_201mVpk": round(230*math.sqrt(2)/0.201),
    "divider_ratio_for_20mVpk": round(230*math.sqrt(2)/0.020)},
  "dynamic_range_60A_to_0p04A_dB": round(20*math.log10(60/0.04),1),
  "note": "20mVpk is a chosen operating point, not physics-mandatory: shunt "
          "250uohm gives 21.2mVpk at 60A (0.90W) but only 3.54mVpk at Ib=10A; "
          "500uohm gives 20mVpk at 28.3A, 42.4mVpk at 60A (PGAx8=339mVpk, in "
          "range) at 1.8W shunt loss. CT burden scales signal without I2R in "
          "primary (isolation, phase/saturation/DC-immunity tradeoffs). Whether "
          "85dB/500Hz at exactly 20mVpk is hard spec is owner/spec decision "
          "(reserved); billing accuracy integrates far below 500Hz BW, so "
          "SNDR at Ib with smaller signal is not directly class accuracy."}

# --- compile measured ---
batches = {}
for p in sorted(HERE.glob("results_*.json")):
    batches[p.name] = json.loads(p.read_text())
ledger = json.loads((HERE/"ledger.json").read_text())
results = {
 "schema": "smrecovery010/analog/1.0",
 "budget": {"cap_ngspice": 24, "spent": len(ledger),
   "basis": "fresh shared cap under autonomous mandate (task), all invocations "
            "incl invalid counted; 009 cap not reused"},
 "ledger": ledger,
 "prior_009": {"tt_base_uV": 664.5, "tt_bias2x_uV": 157.3, "tt_bias4x_uV": -58.9,
   "ff125_bias4x_uV": 449.9, "gate_uV": 500,
   "pga": "Cs8p Cf1p gain8 Cl22p Rf100G noise 1.23uV blocker"},
 "batches": batches,
 "analytic": analytic,
 "verdicts": {
  "chopper": "FAIL corner-robust / CONDITIONAL tt: inI15 tt +256uV PASS "
    "0.686mW min-power tt; inI2 ss125 +295 PASS, ffm40 +428 PASS; ff125 only "
    "inI2+srcnb4 +394 PASS 0.961mW; cold ssm40 inI15 -592 / inI2 -1157 FAIL "
    "(base -24.9). No single selective candidate passes all corners measured. "
    "W-scaling, out/fold/mirror/nb-voltage boosts FAIL/worse. nb tracking "
    "redesign required; global4x ff125 +450 retained as fallback.",
  "GAIN": "PGA servo-as-drawn FAIL (0.85@50Hz, peaking 12.3@500Hz, sign/loop); "
    "009 cap-PGA gain 7.996 retained for Rf version; reset tran step-gain "
    "window 6.96 ripple/ramp-biased, not gain of record.",
  "NOISE_EST": "Servo AC inoise@102k 15.69nV/rtHz ~009 15.66 (chopped est "
    "0.351uV); alias est invalid under peaking ENBW. Resistive-injection servo "
    "added-noise analytic ~0.13uV (Rinj100M). Total vs 0.684 max / 0.50 pref "
    "ESTIMATED only.",
  "TRANSIENT": "Reset tran: offset +788uV in-ref, ripple 6.39mVpp pre / "
    "5.27mVpp post, post-step ramp +5.1mV/cycle. Servo startup not measured "
    "(cap spent; AC OP valid only with Ldc trick).",
  "CHOPPED_NOISE_BLOCKED": True,
  "SNDR_NOT_QUALIFIED": True,
  "sensor_20mV_mandatory": "NO evidence mandatory; operating-point/spec "
    "decision (reserved), see sensor_mapping table."},
}
(HERE/"results.json").write_text(json.dumps(results, indent=1))
print(json.dumps(analytic, indent=1))
print("results.json written, ledger", len(ledger), "/24")
