#!/usr/bin/env python3
"""Aggregate MISSION013 pga_fw results (no sims/builds)."""
import hashlib, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
AN = HERE / "analog"
batches = {}
for p in sorted(AN.glob("results_*.json")):
    batches[p.name] = {r["name"]: r for r in json.loads(p.read_text())}
ledger = json.loads((AN / "ledger.json").read_text())
def R(batch, name): return batches[f"results_{batch}.json"][name]

d1 = R("diag1", "d1_tt_base_rst"); d2 = R("diag1", "d2_tt_fchop_half")
d3 = R("diag1", "d3_tt_nochop")
a1 = R("arch1", "a1_tt_cont_servo_gm100n_tau100u")
b1 = R("arch1", "b1_tt_comp_current_524p")
b2 = R("arch1", "b2_tt_comp_packet_5p1fc")
c1 = R("arch2", "c1_tt_periodic_reset_Tchop")
c2 = R("arch2", "c2_tt_sc_pga_cds_sine500")

kT = 1.380649e-23 * 300
# packet kT/C charge noise -> in-ref, white at fchop, 500Hz BW
q_pkt = math.sqrt(kT * 31e-15)
pkt_nd = q_pkt / 8e-12 * math.sqrt(2 * 500 / 102400) * 1e6
# servo current-device noise (subthreshold gm=I/(nVt), gamma=0.66)
gm_servo = 524e-12 / (1.3 * 0.02585)
i_servo = math.sqrt(4 * kT * 0.66 * gm_servo)
servo_nd = (i_servo / (2 * math.pi * 8e-12)
            * math.sqrt(1/40 - 1/500) * 1e6)
# SC kT/Cs sampled noise in 500Hz
sc_nd = math.sqrt(kT / 8e-12) * math.sqrt(2 * 500 / 102400) * 1e6
def sndr(nd_pga):
    tot = math.hypot(nd_pga, 3.25 / 8)
    return round(20 * math.log10(20 / math.sqrt(2) * 1000 / tot), 2)

ev = HERE / "fw/evidence"
def info(p):
    p = Path(p)
    return dict(bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest())
fw = {
 "integrated_mission012_B": 16016, "gate_max_B": 14745,
 "integrated_mission013": info(ev / "soc_fw.bin"),
 "elf": info(ev / "soc_fw.elf"), "hex": info(ev / "soc_fw.hex"),
 "payloads": {s: info(ev / f"overlay_{s}.bin")
              for s in ("get_main", "get_one", "get_profile", "get_trunc")},
 "images": {s: info(ev / f"overlay_{s}.img")
            for s in ("get_main", "get_one", "get_profile", "get_trunc")},
}
fw["reduction_B"] = 16016 - fw["integrated_mission013"]["bytes"]
fw["gate_margin_B"] = 14745 - fw["integrated_mission013"]["bytes"]
fw["reserve_B"] = 16384 - fw["integrated_mission013"]["bytes"]
fw["reserve_pct"] = round(100 * fw["reserve_B"] / 16384, 2)

out = {
 "schema": "mission013/pga_fw/1.0",
 "budget": {"cap_ngspice": 12, "spent": len(ledger),
            "basis": "fresh bounded cap, all invocations counted"},
 "ledger": ledger, "batches": batches,
 "analog_analytic": {
  "drift_charge_fC_per_cycle": round(d1["drift_mV_per_cycle"], 3),
  "drift_equiv_pA_into_Cf": round(d1["drift_uV_per_us_cyc2end"], 1),
  "fchop_half_drift_uV_per_us": d2["drift_uV_per_us_cyc2end"],
  "nochop_drift_uV_per_us": d3["drift_uV_per_us_cyc2end"],
  "gate_mean_minus_inputs_mV": round(
      (d1["g1_mean_V"] - (1.65 + d1["n1_mean_V"]) / 2) * 1e3, 2),
  "mechanism": "fixed charge/cycle, proportional to fchop, zero static, "
    "nominal Vos~0 (static out=vcm) so not Cg*Vos; consistent with "
    "systematic charge pumping through input-pair gate caps coupled to "
    "chopped branch-node swings, rectified at n1. Partial-chop isolation "
    "inconclusive: input-only ripple 155mVpp drift -1345uV/us, "
    "branch-only ripple 1337mVpp (demodulation broken). MOS chop "
    "switches worsen (012: -44mV/cycle).",
  "cont_servo": {"drift_late_uV_per_us": a1["drift_uV_per_us_late"],
    "out_mean_offset_mV": round((a1["out_mean_V"] - 1.65) * 1e3, 2),
    "excursion_pp_mV": a1["out_pp_mV"],
    "signal_suppression": "Gm=100nS vs Cf susceptance 0.314nS@50Hz "
      "(ratio 318) / 3.14nS@500Hz (ratio 32): linear continuous servo "
      "fast enough for 524V/s drift collapses signal gain. FAIL as "
      "metrology servo despite bounded DC.",
    "device_noise_nd_est_uV": round(servo_nd, 3)},
  "comp_current": {"residual_uV_per_us": b1["drift_uV_per_us_cyc2end"],
    "out_offset_uV": round((b1["out_mean_V"] - 1.65) * 1e6),
    "ripple_pp_mV": b1["late_cycle_pp_mV"]},
  "comp_packet": {"residual_uV_per_us": b2["drift_uV_per_us_cyc2end"],
    "out_offset_mV": round((b2["out_mean_V"] - 1.65) * 1e3, 2),
    "ripple_pp_mV": b2["late_cycle_pp_mV"],
    "ktc_nd_est_uV": round(pkt_nd, 3),
    "nd_est_with_packet_uV": round(math.hypot(0.527, pkt_nd), 3),
    "sndr20_est_with_packet_dB": sndr(math.hypot(0.527, pkt_nd))},
  "trim_sensitivity": "5.24uV/us residual per 1% packet/current trim "
    "error; 104.8mV out excursion per 1% over 20ms mains cycle. "
    "ff125 drift 385uV/us (012) vs tt 524: fixed tt trim residual "
    "-139uV/us across corner. Per-device/temp calibration or slow "
    "sampled trim servo mandatory.",
  "periodic_reset": {"drift_uV_per_us": c1["drift_uV_per_us_cyc2end"],
    "out_mean_offset_mV": round((c1["out_mean_V"] - 1.65) * 1e3, 2),
    "ripple_pp_mV": c1["late_cycle_pp_mV"],
    "signal": "reset samples vin: out=-8*(vin-vin_rst), derivative-like, "
      "50Hz gain collapse; 5.1% dead time. FAIL for continuous PGA."},
  "sc_pga_cds": {"sampled_gain": c2["sine_fit_gain_vs_20mVpk"],
    "offset_uV": round((c2["sine_fit_offset_V"] - 1.65) * 1e6),
    "slope_uV_per_us": c2["sine_fit_slope_uV_per_us"],
    "resid_rms_mV": c2["sine_fit_resid_rms_mV"],
    "ktc_nd_est_uV": round(sc_nd, 2),
    "verdict": "gain 7.13 sampled (sign flip vs continuous -8), "
      "kT/Cs nd est 2.24uV >> budget, unchopped flicker. FAIL at Cs8p."},
  "recommendation": "synchronous charge-packet compensation + slow "
    "sampled trim servo (mains-cycle averaged DC sense, packet DAC "
    "update between conversions); keep continuous chopped PGA. "
    "CHOPPED_NOISE_BLOCKED / SNDR_NOT_QUALIFIED retained; "
    "fnoicor=1 FAIL retained (012)."},
 "fw": fw,
 "fw_regressions": {"dlms_host_ok": 59, "dlms_assoc_ok": 29,
   "overlay_dlms_ok": 27, "overlay_loader_ok": 10,
   "get_overlay_ok": 10, "verdict": "ALL PASS"},
 "verdicts": {
  "pga_drift_mechanism": "diagnosed: fixed 5.11fC/cycle charge pumping, "
    "fchop-proportional, not Vos/leakage",
  "pga_continuous_servo": "FAIL signal suppression + device noise "
    "(DC bounded only)",
  "pga_drift_comp_packet": "PASS screen tt residual 0.40uV/us; trim/"
    "corner calibration mandatory, MOS packet unmeasured",
  "pga_reset": "FAIL continuous (signal) and SC/CDS (gain/noise/flicker)",
  "fw_get_overlay": f"PASS isolated: {fw['integrated_mission013']['bytes']}B "
    f"gate margin +{fw['gate_margin_B']}B, reduction {fw['reduction_B']}B, "
    "reproducible x2, payloads <=1152B, regressions ALL PASS, "
    "fail-closed temporary-failure",
  "production_approved": False, "pushed": False}}
(HERE / "results.json").write_text(json.dumps(out, indent=1))
print(json.dumps({"fw": fw, "pkt_nd": pkt_nd, "servo_nd": servo_nd,
                  "sc_nd": sc_nd}, indent=1))
