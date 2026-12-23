#!/usr/bin/env python3
"""Aggregate MISSION012 analog batch results into results.json (no sims)."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
batches = {}
for p in sorted(HERE.glob("results_*.json")):
    batches[p.name] = json.loads(p.read_text())
ledger = json.loads((HERE/"ledger.json").read_text())
out = {
 "schema": "mission012/analog/1.0",
 "budget": {"cap_ngspice": 24, "spent": len(ledger),
            "basis": "fresh shared cap, all invocations incl failed counted; "
                     "one pre-sim FileNotFound (ngspice PATH) invoked no simulator, not counted"},
 "ledger": ledger,
 "batches": batches,
 "analytic": {
  "mos_tg": {"sizing_assumed": "nfet w20/l0.5 + pfet w40/l0.5 per switch (small: w5/w10), "
             "bulks to rails, rail-to-rail chop gates, no clock driver/dummy/compensation; "
             "integrator SC switches remain ideal ron20 (disclosed)",
             "verdict": "FAIL both sizes tt (large -12.43mV, small +19.76mV vs 500uV gate), "
                        "ff-40 -21.30mV, ss-40 +132.4mV; sign flip with size = Ron/settling vs "
                        "charge-injection tradeoff, no robust size demonstrated"},
  "poly_r": {"assumed_envelope": "+/-20% Rnb value (process+tempco lumped, NOT foundry poly model)",
             "verdict": "PASS worst-direction corners: ff-40 R+20% D429, ss-40 R-20% D51, ff125 R+20% D349"},
  "mismatch": {"foundry": "GF180 sw_stat_mismatch=1 (agauss delvto/mulu0), .options seed verified varying",
               "draws": "tt seed12345 D92, seed777 D18 (nominal 187); ff-40 seed12345 D345 (nominal 434)",
               "verdict": "shift magnitude 89-169uV in 3 draws > ff-40 nominal margin 66uV: MC risk real, "
                          "n=2 tt draws, sigma/yield NOT qualified",
               "deterministic_assumed": "mnc1 gate +1mV equiv Vth: D +9.2uV, asym +1.0mV (small)"},
  "in15_pareto": {"tt": "D318 0.725mW vs inI2 D187 0.889mW",
                  "ffm40": "D230 0.792mW vs D434 0.970mW",
                  "ssm40": "D474 (margin 26uV) 0.657mW vs D251 0.802mW",
                  "verdict": "inI1.5 -18% power, PASS 3/3 measured corners (ss125/ff125 not run, cap); "
                             "ss-40 margin binding, MC shift magnitude exceeds it"},
  "pga_noise": {"measured_gain": "8.000 flat 1-5kHz (Cs8/Cf1/Csv0.25), BW 317kHz tt",
                "inoise_102k_nV": {"tt":16.08,"ss125":20.91,"tt_fnoicor1":21.79,"tt_mos_static":16.78},
                "nd_est_uV": {"tt":0.527,"ss125":0.642,"tt_fnoicor1":0.714,"tt_mos_static":0.546},
                "sndr20_est_dB": {"tt":86.55,"ss125":85.39,"tt_fnoicor1":84.72,"tt_mos_static":86.35},
                "verdict": "011 rescale (0.603uV/85.8dB) refuted as estimate: inoise is input-referred, "
                           "noise-gain ratio changes only 12/10.667->9.25/8. tt est PASS max 0.684, "
                           "FAIL pref 0.50; fnoicor=1 est FAIL max and SNDR<85. "
                           "Stationary PSD estimate only: CHOPPED_NOISE_BLOCKED, SNDR_NOT_QUALIFIED"},
  "pga_drift": {"intrinsic_chop_drift_uV_per_us": {"tt":514,"ff125":385},
                "equiv_input_current_pA": {"tt":514,"ff125":385},
                "mechanism": "chopped input bias current ~Cg*2*Vos*fchop (5.0fC/cycle tt); "
                             "1-10pA leakage droop (1-10uV/us analytic) not separable, negligible vs intrinsic",
                "servo_requirement": "out drift 0.514mV/us tt => correction every 0.19us for <100uV "
                                     "disturbance (011 analytic 100us at 1pA superseded); sv ramp -2.06mV/us; "
                                     "digital servo as drawn FAIL unless high-rate charge packets / continuous servo / drift compensation",
                "sv_step_measured": "+40mV sv step => -10mV out (dout/dsv=-0.25 verified vs drift extrapolation)",
                "reset": "ideal reset switch recovers railed IC (0.31V) ff125 by cycle1 (~10-20us); "
                         "tt offset +787uV in-ref, ripple 6.4mVpp pre / 5.3mVpp post (ideal chop switches)",
                "mos_chop_pga": "FAIL: drift -44mV/cycle, ripple 48-57mVpp, offset -7.42mV in-ref"}},
 "verdicts": {
  "chopper_mos_switches": "FAIL (both TG sizes, all measured corners) - 011 all-corner PASS was ideal-switch only, NOT realizable as drawn",
  "chopper_poly_r": "PASS assumed +/-20% worst-direction (not foundry model)",
  "chopper_mismatch_mc": "3 foundry draws PASS but shift > nominal margin; yield NOT qualified",
  "in15_vs_in2": "inI1.5 Pareto: -18% power, ss-40 D474 margin 26uV binding",
  "pga_gain_noise": "gain 8.000 measured; nd est tt 0.527uV / SNDR est 86.6dB (011 85.8 refuted as estimate); fnoicor=1 FAIL est; CHOPPED_NOISE_BLOCKED retained",
  "pga_startup_reset": "reset recovery PASS (ideal switch); offset/ripple retained",
  "pga_leakage_servo": "FAIL as drawn: intrinsic chop drift dominates leakage, servo rate requirement ~500x tighter than 011 analytic",
  "CHOPPED_NOISE_BLOCKED": True, "SNDR_NOT_QUALIFIED": True, "production_approved": False}}
(HERE/"results.json").write_text(json.dumps(out, indent=1))
print("spent", len(ledger), "batches", list(batches))
